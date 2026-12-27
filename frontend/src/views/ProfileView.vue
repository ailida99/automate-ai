<template>
  <div class="page-section profile-page">
    <div class="page-heading">
      <div>
        <span class="eyebrow">DRIVER DNA</span>
        <h1>购车画像</h1>
        <p>保存预算与偏好，Agent 会在推荐时自动参考你的长期需求。</p>
      </div>
      <el-button type="primary" :loading="saving" @click="save">保存画像</el-button>
    </div>

    <div class="profile-grid">
      <el-card shadow="never" class="profile-card">
        <template #header>
          <div class="card-heading"><el-icon><User /></el-icon><span>基本信息</span></div>
        </template>
        <div class="identity-block">
          <div class="avatar large">{{ auth.user?.username?.slice(0, 1).toUpperCase() || 'A' }}</div>
          <div>
            <h3>{{ auth.user?.username }}</h3>
            <p>{{ auth.user?.email }}</p>
          </div>
        </div>
        <el-divider />
        <el-form label-position="top">
          <el-form-item label="预算范围（万元）">
            <div class="range-inputs">
              <el-input-number v-model="profile.budget_min" :min="0" :controls="false" placeholder="最低" />
              <span>至</span>
              <el-input-number v-model="profile.budget_max" :min="0" :controls="false" placeholder="最高" />
            </div>
          </el-form-item>
          <el-form-item label="偏好品牌">
            <el-select v-model="profile.preferred_brand_ids" multiple clearable placeholder="不限品牌">
              <el-option v-for="brand in brands" :key="brand.id" :label="brand.name" :value="brand.id" />
            </el-select>
          </el-form-item>
          <el-form-item label="能源类型">
            <el-checkbox-group v-model="profile.energy_types">
              <el-checkbox value="纯电">纯电</el-checkbox>
              <el-checkbox value="插电混动">插电混动</el-checkbox>
              <el-checkbox value="燃油">燃油</el-checkbox>
            </el-checkbox-group>
          </el-form-item>
          <el-form-item label="车型偏好">
            <el-checkbox-group v-model="profile.car_types">
              <el-checkbox v-for="item in carTypes" :key="item" :value="item">{{ item }}</el-checkbox>
            </el-checkbox-group>
          </el-form-item>
        </el-form>
      </el-card>

      <el-card shadow="never" class="profile-card">
        <template #header>
          <div class="card-heading"><el-icon><Compass /></el-icon><span>使用场景与优先级</span></div>
        </template>
        <el-form label-position="top">
          <el-form-item label="主要使用场景">
            <el-checkbox-group v-model="profile.usage_scenes">
              <el-checkbox v-for="item in usageScenes" :key="item" :value="item">{{ item }}</el-checkbox>
            </el-checkbox-group>
          </el-form-item>
          <el-form-item label="空间优先级">
            <el-select v-model="profile.space_preference" clearable placeholder="不特别要求">
              <el-option label="低" value="low" /><el-option label="中" value="medium" /><el-option label="高" value="high" />
            </el-select>
          </el-form-item>
          <el-form-item label="经济性优先级">
            <el-select v-model="profile.economy_preference" clearable placeholder="不特别要求">
              <el-option label="低" value="low" /><el-option label="中" value="medium" /><el-option label="高" value="high" />
            </el-select>
          </el-form-item>
          <el-form-item label="舒适性优先级">
            <el-select v-model="profile.comfort_preference" clearable placeholder="不特别要求">
              <el-option label="低" value="low" /><el-option label="中" value="medium" /><el-option label="高" value="high" />
            </el-select>
          </el-form-item>
          <el-form-item label="动力优先级">
            <el-select v-model="profile.power_preference" clearable placeholder="不特别要求">
              <el-option label="低" value="low" /><el-option label="中" value="medium" /><el-option label="高" value="high" />
            </el-select>
          </el-form-item>
          <el-form-item label="补充说明">
            <el-input v-model="profile.notes" type="textarea" :rows="3" placeholder="例如：经常跑高速，需要后排空间和辅助驾驶" />
          </el-form-item>
        </el-form>
      </el-card>
    </div>

    <el-card shadow="never" class="favorites-card">
      <template #header>
        <div class="card-heading"><el-icon><Star /></el-icon><span>我的收藏</span><small>{{ favorites.length }} 款</small></div>
      </template>
      <el-empty v-if="!favorites.length" description="还没有收藏车型">
        <el-button type="primary" plain @click="router.push('/cars')">去选车</el-button>
      </el-empty>
      <div v-else class="favorite-list">
        <div v-for="car in favorites" :key="car.id" class="favorite-item">
          <div>
            <strong>{{ car.brand_name }} {{ car.name }}</strong>
            <span>{{ car.energy_type }} · {{ car.car_type }} · {{ formatPrice(car.price_min) }}-{{ formatPrice(car.price_max) }} 万</span>
          </div>
          <el-button link type="danger" @click="removeFavorite(car.id)">移除</el-button>
        </div>
      </div>
    </el-card>
  </div>
</template>
<script setup lang="ts">
import { onMounted, reactive, ref } from 'vue'
import { useRouter } from 'vue-router'
import { ElMessage } from 'element-plus'
import { api, apiErrorMessage } from '../api/client'
import type { ApiResponse, Brand, CarListItem } from '../api/types'
import { useAuthStore } from '../stores/auth'

const router = useRouter()
const auth = useAuthStore()
const brands = ref<Brand[]>([])
const favorites = ref<CarListItem[]>([])
const saving = ref(false)

const carTypes = ['轿车', 'SUV', 'MPV', '跑车', '皮卡']
const usageScenes = ['通勤', '家庭出行', '长途', '性能', '商务']

const profile = reactive<{
  budget_min: number | null
  budget_max: number | null
  preferred_brand_ids: number[]
  energy_types: string[]
  car_types: string[]
  usage_scenes: string[]
  space_preference: string | null
  economy_preference: string | null
  comfort_preference: string | null
  power_preference: string | null
  notes: string
}>({
  budget_min: null,
  budget_max: null,
  preferred_brand_ids: [],
  energy_types: [],
  car_types: [],
  usage_scenes: [],
  space_preference: null,
  economy_preference: null,
  comfort_preference: null,
  power_preference: null,
  notes: '',
})

onMounted(async () => {
  await Promise.all([loadProfile(), loadBrands(), loadFavorites()])
})

async function loadProfile() {
  try {
    const response = await api.get<ApiResponse<Record<string, unknown>>>('/users/profile')
    const data = response.data.data
    profile.budget_min = data.budget_min == null ? null : Number(data.budget_min)
    profile.budget_max = data.budget_max == null ? null : Number(data.budget_max)
    profile.preferred_brand_ids = (data.preferred_brand_ids as number[]) || []
    profile.energy_types = (data.energy_types as string[]) || []
    profile.car_types = (data.car_types as string[]) || []
    profile.usage_scenes = (data.usage_scenes as string[]) || []
    profile.space_preference = (data.space_preference as string | null) || null
    profile.economy_preference = (data.economy_preference as string | null) || null
    profile.comfort_preference = (data.comfort_preference as string | null) || null
    profile.power_preference = (data.power_preference as string | null) || null
    profile.notes = (data.notes as string) || ''
  } catch (error) {
    ElMessage.error(apiErrorMessage(error))
  }
}

async function loadBrands() {
  try {
    const response = await api.get<ApiResponse<Brand[]>>('/cars/brands')
    brands.value = response.data.data
  } catch {
    brands.value = []
  }
}

async function loadFavorites() {
  try {
    const response = await api.get<ApiResponse<CarListItem[]>>('/users/favorites')
    favorites.value = response.data.data
  } catch {
    favorites.value = []
  }
}

async function save() {
  if (saving.value) return
  if (profile.budget_min != null && profile.budget_max != null && profile.budget_min > profile.budget_max) {
    ElMessage.warning('最低预算不能高于最高预算')
    return
  }
  saving.value = true
  try {
    await api.put('/users/profile', { ...profile, notes: profile.notes || null })
    ElMessage.success('购车画像已保存')
  } catch (error) {
    ElMessage.error(apiErrorMessage(error))
  } finally {
    saving.value = false
  }
}

async function removeFavorite(carId: number) {
  try {
    await api.delete(`/users/favorites/${carId}`)
    favorites.value = favorites.value.filter((item) => item.id !== carId)
    ElMessage.success('已移除收藏')
  } catch (error) {
    ElMessage.error(apiErrorMessage(error))
  }
}

function formatPrice(value: string | number) {
  return Number(value).toFixed(2).replace(/\.00$/, '')
}
</script>