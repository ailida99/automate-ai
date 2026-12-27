from __future__ import annotations

import json
import re
from typing import Any

from app.agents.intent import classify_intent, normalize
from app.agents.router import (
    detect_requested_brand,
    extract_budget,
    extract_requirements,
    find_car_ids,
    vehicle_brand_exists,
)
from app.agents.state import AgentState
from app.agents.tools import TOOL_MAP
from app.db.session import get_session_factory
from app.models.user import SysUser
from app.repositories import user_repository
from app.services.llm_service import LLMService


def _tool_result(state: AgentState, name: str, args: dict[str, Any], result: Any) -> tuple[list[dict], dict]:
    calls = list(state.get("tool_calls", []))
    calls.append({"name": name, "args": args, "status": "ok"})
    results = dict(state.get("tool_results", {}))
    results[name] = result
    return calls, results


def _safe_tool(state: AgentState, name: str, args: dict[str, Any]) -> tuple[Any, list[dict], dict]:
    calls = list(state.get("tool_calls", []))
    results = dict(state.get("tool_results", {}))
    try:
        result = TOOL_MAP[name].invoke(args)
        calls.append({"name": name, "args": args, "status": "ok"})
        results[name] = result
        return result, calls, results
    except Exception as exc:
        result = {"status": "error", "message": str(exc)}
        calls.append({"name": name, "args": args, "status": "error", "error": str(exc)})
        results[name] = result
        return result, calls, results


def _llm_answer(llm: LLMService, system_prompt: str, user_prompt: str, fallback: str) -> str:
    return llm.generate(system_prompt, user_prompt) or fallback


def _has_profile_criteria(profile: Any) -> bool:
    if not profile:
        return False
    return any(
        [
            profile.budget_min is not None,
            profile.budget_max is not None,
            bool(profile.preferred_brand_ids),
            bool(profile.energy_types),
            bool(profile.car_types),
            bool(profile.usage_scenes),
        ]
    )


_SLOT_VALUE = re.compile(r"\d|万|座|纯电|混动|燃油|suv|轿车|mpv|四驱|续航")
_SEATS_IN_TEXT = re.compile(r"[一二两三四五六七八九十\d]+\s*(?:个座位|个座|人座|座)")
_RANGE_IN_TEXT = re.compile(r"(?:续航|能跑|跑)\s*\d+|\d+\s*(?:公里|km)")
_OFF_TOPIC = re.compile(r"便宜点|便宜些|能优惠|有优惠|砍价|打折|最低多少|试驾预约|实体店|门店在哪")
_MODEL_TOKEN = re.compile(r"[A-Za-z]{1,4}\s?\d{1,3}")


def _looks_like_slot_value(message: str) -> bool:
    """判断这句话是不是在补充条件，而不是一句新的寒暄。"""

    return bool(_SLOT_VALUE.search(normalize(message)))


def _context_with(
    state: AgentState,
    *,
    requirements: dict[str, Any] | None = None,
    last_car_ids: list[int] | None = None,
    pending_intent: str | None = None,
) -> dict[str, Any]:
    """保留上一轮条件和推荐过的车型，方便「换成SUV」「这车怎么样」这类追问。"""

    context = dict(state.get("context") or {})
    context["requirements"] = (
        dict(requirements) if requirements is not None else dict(context.get("requirements") or {})
    )
    context["pending_intent"] = pending_intent
    if last_car_ids is not None:
        context["last_car_ids"] = list(last_car_ids)
    return context


class AgentNodes:
    def __init__(self, llm: LLMService | None = None) -> None:
        self.llm = llm or LLMService()

    def preprocess(self, state: AgentState) -> dict:
        message = re.sub(r"\s+", " ", state.get("message", "")).strip()
        return {
            "message": message,
            "context": dict(state.get("context") or {}),
            "tool_calls": [],
            "tool_results": {},
            "citations": [],
            "recommendation": None,
            "comparison": None,
            "need_followup": False,
            "error": None,
        }

    def _llm_extract(self, message: str, history: list[dict], context: dict) -> dict:
        if not self.llm.available:
            return {}
        prompt = f"""
你是 AutoMate AI 汽车推荐 Agent 的需求解析器。请只输出严格 JSON，不要 Markdown、不要解释。
可选意图：recommend（推荐）、compare（对比）、detail（车型详情）、knowledge（汽车知识）、general（普通对话）。
判断意图时请按语义理解，不要依赖固定说法。用户可能说得很口语，例如
“家里添了二胎想换个大点的车”属于 recommend，“这两台哪个更值”属于 compare，
“冬天开电车要注意什么”属于 knowledge，“这车落地多少”属于 detail。
如果当前消息只是补充条件（例如只说“十五万左右”“七座的”），请沿用上一轮意图：
{context.get("pending_intent") or "无"}
议价、优惠、试驾预约、门店位置这类与选车无关的问题，归为 general。
同时提取用户购车条件，字段必须使用：
budget_min、budget_max、brand_ids、car_types、energy_types、seats_min、seats_exact、seats_max、range_min、usage_scenes、
space_preference、economy_preference、comfort_preference、power_preference。
偏好级别使用 low、medium、high。没有提到的字段不要输出或输出 null。
只提取用户明确说过的条件，不要根据家庭情况推测座位数，也不要凭空补续航里程或预算。
最近对话：{json.dumps(history[-6:], ensure_ascii=False)}
上一轮上下文：{json.dumps(context, ensure_ascii=False)}
当前用户消息：{message}
输出格式示例：{{"intent":"recommend","budget_min":10,"budget_max":20,"energy_types":["纯电"],"usage_scenes":["通勤"]}}
"""
        raw = self.llm.generate("你是严格 JSON 解析器，只输出 JSON。", prompt)
        if not raw:
            return {}
        try:
            start = raw.find("{")
            end = raw.rfind("}")
            return json.loads(raw[start : end + 1]) if start >= 0 and end > start else {}
        except Exception:
            return {}

    def understand(self, state: AgentState) -> dict:
        message = state.get("message", "")
        context = state.get("context") or {}
        pending_intent = context.get("pending_intent")

        with get_session_factory()() as db:
            requirements = extract_requirements(message, context, db)
            keyword_requirements = dict(requirements)
            llm_data = self._llm_extract(message, state.get("history", []), context)
            intent, _source = classify_intent(message, llm_data.get("intent"), pending_intent)
            # 模型把补充条件当成寒暄时，用上一轮意图兜住。
            if intent == "general" and pending_intent and _looks_like_slot_value(message):
                intent = pending_intent
            # 议价、门店这类问题不属于选车需求，避免被当成推荐再列一遍车型。
            if _OFF_TOPIC.search(message):
                intent = "general"
            for key in (
                "budget_min", "budget_max", "seats_min", "seats_exact", "seats_max", "range_min",
                "car_types", "energy_types", "usage_scenes",
                "space_preference", "economy_preference", "comfort_preference", "power_preference", "safety_preference",
            ):
                value = llm_data.get(key)
                if value not in (None, "", []):
                    requirements[key] = value
            # 模型容易把“二胎”推断成“必须七座”，这类硬性条件必须由用户亲口说出。
            if not _SEATS_IN_TEXT.search(message):
                for key in ("seats_min", "seats_exact", "seats_max"):
                    if key not in keyword_requirements:
                        requirements.pop(key, None)
            if not _RANGE_IN_TEXT.search(message) and "range_min" not in keyword_requirements:
                requirements.pop("range_min", None)
            # 用户明确写了金额时以规则解析为准，避免模型把 200k 当成 200 万。
            explicit_min, explicit_max = extract_budget(message)
            if explicit_min is not None or explicit_max is not None:
                requirements.pop("budget_min", None)
                requirements.pop("budget_max", None)
                if explicit_min is not None:
                    requirements["budget_min"] = explicit_min
                if explicit_max is not None:
                    requirements["budget_max"] = explicit_max
            if requirements.get("seats_exact"):
                requirements.pop("seats_min", None)
                requirements.pop("seats_max", None)
            user = user_repository.get_user_by_id(db, state.get("user_id", 0))
            if intent in {"compare", "detail"}:
                car_ids = find_car_ids(message, context, db)
                if not car_ids:
                    previous_ids = list(context.get("last_car_ids") or [])
                    if intent == "compare":
                        # 「这两台」按两台比，否则默认取最近推荐的前三台。
                        limit = 2 if re.search(r"这两|这两款|两台|两款|两个", message) else 3
                        car_ids = previous_ids[:limit]
                    else:
                        car_ids = previous_ids[:1]
                if car_ids:
                    requirements["car_ids"] = car_ids

            requested_brand = detect_requested_brand(message)
            unsupported_brand = bool(
                requested_brand
                and not requirements.get("car_ids")
                and not vehicle_brand_exists(db, requested_brand)
            )

        missing: list[str] = []
        follow_up_question = None
        if intent == "recommend":
            has_profile = _has_profile_criteria(user.profile if user else None)
            if not has_profile and not any(
                requirements.get(key)
                for key in ("budget_min", "budget_max", "energy_types", "car_types", "usage_scenes", "brand_ids")
            ):
                missing = ["购车条件"]
                follow_up_question = (
                    "可以帮你推荐车型。请先告诉我预算范围、能源类型、车型类型或主要使用场景中的至少一项，"
                    "例如：预算 15-20 万，纯电 SUV，主要用于通勤。"
                )
        elif intent == "compare":
            compare_ids = requirements.get("car_ids") or []
            if len(compare_ids) == 1:
                missing = ["对比车型"]
                follow_up_question = "还需要另一款车才能对比，例如「星河 S1 对比 远山 X3」。"
            elif len(compare_ids) < 2:
                missing = ["对比车型"]
                follow_up_question = "请提供要对比的 2～3 款车型 ID 或名称，例如：对比 1 和 2。"
        elif intent == "detail":
            if not requirements.get("car_ids"):
                missing = ["车型"]
                token = _MODEL_TOKEN.search(message)
                if token:
                    follow_up_question = (
                        f"没有找到「{token.group(0)}」这款车。可以说具体车型名，"
                        "例如「星河 S1」「远山 X3」，我再帮你看参数和价格。"
                    )
                else:
                    follow_up_question = "你想看哪款车？可以说车型名，例如「星河 S1」「远山 X3」。"

        if unsupported_brand:
            missing = ["车型数据"]
            follow_up_question = (
                f"目前库里还没有「{requested_brand}」的车型，给不出可靠的价格和参数。"
                "可以告诉我预算、能源类型和用途，我先按现有车型帮你筛；"
                "想指定这个品牌的话，也可以把具体车型告诉我，后续补充车型数据后再看。"
            )

        next_action = "follow_up" if missing else intent
        return {
            "intent": intent,
            "requirements": requirements,
            "missing_slots": missing,
            "follow_up_question": follow_up_question,
            "next_action": next_action,
        }

    def route(self, state: AgentState) -> str:
        return state.get("next_action", "general")

    def recommend(self, state: AgentState) -> dict:
        requirements = state.get("requirements", {})
        search_args = {
            "brand_id": (requirements.get("brand_ids") or [None])[0],
            "energy_type": (requirements.get("energy_types") or [None])[0],
            "drive_type": (requirements.get("drive_types") or [None])[0],
            "car_type": (requirements.get("car_types") or [None])[0],
            "min_price": requirements.get("budget_min"),
            "max_price": requirements.get("budget_max"),
            "seats_min": requirements.get("seats_min"),
            "seats_exact": requirements.get("seats_exact"),
            "seats_max": requirements.get("seats_max"),
            "range_min": requirements.get("range_min"),
            "page_size": 20,
        }
        profile_result, calls, results = _safe_tool(
            state, "get_user_profile", {"user_id": state["user_id"]}
        )
        current_state = {**state, "tool_calls": calls, "tool_results": results}
        search_result, calls, results = _safe_tool(current_state, "search_cars", search_args)
        current_state = {**state, "tool_calls": calls, "tool_results": results}
        recommend_result, calls, results = _safe_tool(
            current_state,
            "recommend_cars",
            {"user_id": state["user_id"], "requirements": requirements},
        )
        # 画像条件可能比用户刚说出的需求更严格，过滤到空结果时先忽略画像再试一次。
        if recommend_result.get("status") != "error" and not recommend_result.get("items"):
            relaxed_result, calls, results = _safe_tool(
                {**current_state, "tool_calls": calls, "tool_results": results},
                "recommend_cars",
                {
                    "user_id": state["user_id"],
                    "requirements": {**requirements, "use_profile": False},
                },
            )
            if relaxed_result.get("status") != "error" and relaxed_result.get("items"):
                recommend_result = relaxed_result
        if recommend_result.get("status") == "error" or "items" not in recommend_result:
            message = recommend_result.get("message", "推荐服务暂时不可用")
            return {
                "answer": f"推荐暂不可用：{message}",
                "error": message,
                "tool_calls": calls,
                "tool_results": results,
                "context": _context_with(state),
                "recommendation": recommend_result,
            }

        items = recommend_result.get("items", [])
        if not items:
            seats_exact = requirements.get("seats_exact")
            seats_max = requirements.get("seats_max")
            if seats_exact:
                no_result_answer = (
                    f"当前车型库中没有符合 {seats_exact} 座条件的车型，不会用其他座位数的车型替代。\n"
                    f"如果你能接受 {seats_exact} 座以上，可以告诉我，我再按“至少 {seats_exact} 座”重新筛选。"
                )
            elif seats_max:
                no_result_answer = (
                    f"当前车型库中没有找到 {seats_max} 座及以下的车型，不会用座位数更多的车型替代。"
                )
            else:
                no_result_answer = "当前条件下没有找到匹配车型。可以适当放宽预算、能源类型或车型类型后重试。"
            return {
                "answer": no_result_answer,
                "tool_calls": calls,
                "tool_results": results,
                "context": _context_with(state),
                "recommendation": recommend_result,
            }

        lines = ["根据你的条件，推荐如下车型："]
        for item in items[:5]:
            car = item["car"]
            reasons = "；".join(item.get("reasons", []))
            lines.append(
                f"{item['rank']}. {car['brand_name']} {car['name']}，"
                f"指导价 {car['price_min']}-{car['price_max']} 万，"
                f"{car['energy_type']}，匹配度 {item['total_score']} 分。{reasons}"
            )
        fallback = "\n".join(lines)
        payload = [
            {
                "排名": item["rank"],
                "品牌": item["car"]["brand_name"],
                "车型": item["car"]["name"],
                "指导价": f"{item['car']['price_min']}-{item['car']['price_max']} 万",
                "能源类型": item["car"]["energy_type"],
                "车型类型": item["car"]["car_type"],
                "座位数": item["car"].get("seats"),
                "续航公里": item["car"].get("range_km"),
                "匹配度": item["total_score"],
                "推荐理由": item.get("reasons", []),
            }
            for item in items[:8]
        ]
        answer = _llm_answer(
            self.llm,
            "你是 AutoMate 汽车推荐顾问。根据结构化推荐结果生成简洁、客观的中文推荐说明，"
            "不得修改价格、参数或评分，不得编造车辆信息，也不要提及数据来源、演示或示例属性。",
            f"用户条件：{json.dumps(requirements, ensure_ascii=False)}\n"
            f"推荐结果：{json.dumps(payload, ensure_ascii=False)}",
            fallback,
        )
        return {
            "answer": answer,
            "tool_calls": calls,
            "tool_results": results,
            "recommendation": recommend_result,
            "context": _context_with(
                state,
                requirements=requirements,
                last_car_ids=[item["car"]["id"] for item in items[:3]],
            ),
        }

    def compare(self, state: AgentState) -> dict:
        car_ids = state.get("requirements", {}).get("car_ids", [])
        result, calls, results = _safe_tool(state, "compare_cars", {"car_ids": car_ids})
        if result.get("status") == "error" or "cars" not in result:
            message = result.get("message", "车型对比失败")
            return {"answer": f"车型对比暂不可用：{message}", "error": message, "tool_calls": calls, "tool_results": results}
        cars = result["cars"]
        lines = ["车型对比结果："]
        for car in cars:
            spec = car.get("specification") or {}
            lines.append(
                f"• {car['name']}：{car['price_min']}-{car['price_max']} 万，"
                f"{car['energy_type']}，续航 {car['range_km'] or '未知'} km，"
                f"轴距 {car['wheelbase_mm'] or '未知'} mm，智能驾驶 {car['smart_driving_level'] or '未知'}；"
                f"电池 {spec.get('battery_capacity_kwh') or '未知'} kWh。"
            )
        fallback = "\n".join(lines)
        answer = _llm_answer(
            self.llm,
            "你是汽车参数分析顾问。只能基于给定数据库参数做对比分析，不得编造参数。",
            f"用户问题：{state.get('message')}\n车型参数：{json.dumps(result, ensure_ascii=False)[:8000]}",
            fallback,
        )
        return {
            "answer": answer,
            "tool_calls": calls,
            "tool_results": results,
            "comparison": result,
            "context": _context_with(state),
        }

    def detail(self, state: AgentState) -> dict:
        car_ids = state.get("requirements", {}).get("car_ids", [])
        result, calls, results = _safe_tool(state, "get_car_detail", {"car_id": car_ids[0]})
        if result.get("status") == "error" or "id" not in result:
            message = result.get("message", "车型不存在")
            return {"answer": f"没有查到该车型：{message}", "error": message, "tool_calls": calls, "tool_results": results}
        fallback = (
            f"{result['brand_name']} {result['name']}，指导价 {result['price_min']}-{result['price_max']} 万，"
            f"能源类型 {result['energy_type']}，车型 {result['car_type']}，"
            f"续航 {result['range_km'] or '未知'} km，轴距 {result['wheelbase_mm'] or '未知'} mm。"
        )
        answer = _llm_answer(
            self.llm,
            "你是汽车产品顾问，只能基于给定数据库参数回答，不得编造。",
            f"用户问题：{state.get('message')}\n车型参数：{json.dumps(result, ensure_ascii=False)[:8000]}",
            fallback,
        )
        return {
            "answer": answer,
            "tool_calls": calls,
            "tool_results": results,
            "context": _context_with(state),
        }

    def knowledge(self, state: AgentState) -> dict:
        result, calls, results = _safe_tool(
            state, "search_knowledge", {"query": state.get("message", ""), "top_k": 6}
        )
        if result.get("status") == "error":
            message = result.get("message", "知识库暂不可用")
            return {
                "answer": f"知识库检索暂不可用：{message}",
                "error": message,
                "tool_calls": calls,
                "tool_results": results,
                "context": _context_with(state),
            }
        hits = result.get("hits", [])
        citations = [
            {
                "document_id": hit["document_id"],
                "chunk_index": hit["chunk_index"],
                "title": hit["title"],
                "source": hit["source"],
                "content": hit["content"],
                "score": hit["score"],
            }
            for hit in hits
        ]
        if not hits:
            answer = "知识库暂时没有检索到相关内容，建议换一种问法或补充具体车型/技术点。"
        else:
            context_text = "\n\n".join(
                f"[{index}] {hit['title']}（{hit['source']}）：{hit['content']}"
                for index, hit in enumerate(hits, start=1)
            )
            fallback = f"根据知识库「{hits[0]['title']}」：{hits[0]['content'][:500]}"
            answer = _llm_answer(
                self.llm,
                "你是汽车知识库问答助手，只能根据给定资料回答，资料不足时明确说明，不要编造。",
                f"资料：\n{context_text}\n\n用户问题：{state.get('message')}",
                fallback,
            )
        return {
            "answer": answer,
            "citations": citations,
            "tool_calls": calls,
            "tool_results": results,
            "context": _context_with(state),
        }

    def general(self, state: AgentState) -> dict:
        message = state.get("message", "")
        fallback = "我是 AutoMate AI 汽车推荐助手，可以帮你选车、对比车型、查询配置和回答汽车知识。"
        answer = _llm_answer(
            self.llm,
            "你是 AutoMate AI 汽车推荐助手。简短回答，不编造实时数据，遇到业务问题引导用户提供预算、能源类型、车型或使用场景。",
            message,
            fallback,
        )
        return {
            "answer": answer,
            "tool_calls": state.get("tool_calls", []),
            "tool_results": state.get("tool_results", {}),
            "context": _context_with(state),
        }

    def follow_up(self, state: AgentState) -> dict:
        context = {
            "pending_intent": state.get("intent"),
            "requirements": state.get("requirements", {}),
        }
        return {
            "answer": state.get("follow_up_question") or "请补充更多购车条件。",
            "need_followup": state.get("missing_slots") != ["车型数据"],
            "context": context,
            "tool_calls": state.get("tool_calls", []),
            "tool_results": state.get("tool_results", {}),
        }

    def finalize(self, state: AgentState) -> dict:
        answer = (state.get("answer") or "").strip()
        if not answer:
            answer = state.get("error") or "暂时无法完成这个请求，请稍后重试或补充更多信息。"
        return {"answer": answer}


def build_graph(llm: LLMService | None = None):
    from langgraph.graph import END, START, StateGraph

    nodes = AgentNodes(llm)
    workflow = StateGraph(AgentState)
    workflow.add_node("preprocess", nodes.preprocess)
    workflow.add_node("understand", nodes.understand)
    workflow.add_node("recommend", nodes.recommend)
    workflow.add_node("compare", nodes.compare)
    workflow.add_node("detail", nodes.detail)
    workflow.add_node("knowledge", nodes.knowledge)
    workflow.add_node("general", nodes.general)
    workflow.add_node("follow_up", nodes.follow_up)
    workflow.add_node("finalize", nodes.finalize)

    workflow.add_edge(START, "preprocess")
    workflow.add_edge("preprocess", "understand")
    workflow.add_conditional_edges(
        "understand",
        nodes.route,
        {
            "recommend": "recommend",
            "compare": "compare",
            "detail": "detail",
            "knowledge": "knowledge",
            "general": "general",
            "follow_up": "follow_up",
        },
    )
    for node in ("recommend", "compare", "detail", "knowledge", "general", "follow_up"):
        workflow.add_edge(node, "finalize")
    workflow.add_edge("finalize", END)
    return workflow.compile()







