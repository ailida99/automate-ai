<template>
  <div class="page-section cars-page">
    <div class="page-heading">
      <div>
        <span class="eyebrow">VEHICLE EXPLORER</span>
        <h1>选车中心</h1>
        <p>从结构化车型库中筛选、查看配置并对比候选车型。</p>
      </div>
      <div class="heading-stat"><strong>{{ total }}</strong><span>款在售车型</span></div>
    </div>

    <el-card shadow="never" class="filter-card">
      <div class="filter-grid">
        <el-input v-model="filters.keyword" clearable placeholder="搜索品牌、车系或车型" :prefix-icon="Search" @keyup.enter="search" />
        <el-select v-model="filters.brand_id" clearable placeholder="品牌" @change="search">
          <el-option v-for="brand in brands" :key="brand.id" :label="brand.name" :value="brand.id" />
        </el-select>
        <el-select v-model="filters.energy_type" clearable placeholder="能源类型" @change="search">
          <el-option v-for="item in energyTypes" :key="item" :label="item" :value="item" />
        </el-select>
        <el-select v-model="filters.car_type" clearable placeholder="车型" @change="search">
          <el-option v-for="item in carTypes" :key="item" :label="item" :value="item" />
        </el-select>
        <el-input-number v-model="filters.min_price" :min="0" :controls="false" placeholder="最低价" />
        <el-input-number v-model="filters.max_price" :min="0" :controls="false" placeholder="最高价" />
        <el-button type="primary" @click="search"><el-icon><Search /></el-icon>筛选</el-button>
        <el-button @click="clearFilters">重置</el-button>
      </div>
    </el-card>

    <div class="result-toolbar">
      <div class="result-count">找到 <strong>{{ total }}</strong> 款车型</div>
      <div class="compare-tools">
        <span v-if="selectedCars.length">已选择 {{ selectedCars.length }}/3 款</span>
        <el-button type="primary" plain :disabled="selectedCars.length < 2" @click="openCompare">
          开始对比
        </el-button>
      </div>
    </div>

    <div v-loading="loading" class="car-grid">
      <article v-for="car in cars" :key="car.id" class="car-card">
        <div class="car-image">
          <el-image v-if="car.images?.[0]" :src="car.images[0]" fit="cover">
            <template #error><div class="image-placeholder"><el-icon><Van /></el-icon></div></template>
          </el-image>
          <div v-else class="image-placeholder"><el-icon><Van /></el-icon></div>
          <el-tag v-if="car.is_demo" class="demo-tag" size="small" effect="dark">DEMO</el-tag>
          <button class="favorite-button" type="button" @click="toggleFavorite(car)">
            <el-icon><StarFilled v-if="favoriteIds.has(car.id)" /><Star v-else /></el-icon>
          </button>
        </div>
        <div class="car-card-body">
          <div class="car-card-title">
            <div>
              <span class="car-brand">{{ car.brand_name }}</span>
              <h3>{{ car.name }}</h3>
            </div>
            <el-checkbox
              :model-value="selectedIds.includes(car.id)"
              @change="handleCompareChange(car, $event)"
            />
          </div>
          <div class="price-line">
            <strong>{{ formatPrice(car.price_min) }} - {{ formatPrice(car.price_max) }}</strong>
            <span>万</span>
          </div>
          <div class="spec-pills">
            <span>{{ car.energy_type }}</span>
            <span>{{ car.car_type }}</span>
            <span>{{ car.seats || '—' }} 座</span>
            <span>{{ car.range_km || '—' }} km</span>
          </div>
          <div class="car-card-footer">
            <span>{{ car.smart_driving_level || '配置待补充' }}</span>
            <el-button link type="primary" @click="openDetail(car.id)">查看详情 <el-icon><ArrowRight /></el-icon></el-button>
          </div>
        </div>
      </article>
    </div>

    <el-empty v-if="!loading && !cars.length" description="没有找到匹配车型，试试放宽筛选条件" />
    <div class="pagination-row">
      <el-pagination
        v-model:current-page="page"
        :page-size="pageSize"
        :total="total"
        layout="prev, pager, next"
        @current-change="loadCars"
      />
    </div>

    <el-dialog v-model="detailVisible" title="车型详情" width="760px" class="detail-dialog">
      <div v-if="detail" class="detail-content">
        <div class="detail-hero">
          <div class="detail-image">
            <el-image v-if="detail.images?.[0]" :src="detail.images[0]" fit="cover" />
            <div v-else class="image-placeholder"><el-icon><Van /></el-icon></div>
          </div>
          <div>
            <span class="car-brand">{{ detail.brand_name }} · {{ detail.series_name }}</span>
            <h2>{{ detail.name }}</h2>
            <div class="price-line large">{{ formatPrice(detail.price_min) }} - {{ formatPrice(detail.price_max) }} 万</div>
            <p>{{ detail.description }}</p>
            <div class="spec-pills">
              <span>{{ detail.energy_type }}</span><span>{{ detail.car_type }}</span>
              <span>{{ detail.seats || '—' }} 座</span><span>{{ detail.range_km || '—' }} km</span>
            </div>
          </div>
        </div>
        <el-divider />
        <el-descriptions :column="3" border>
          <el-descriptions-item label="轴距">{{ detail.wheelbase_mm || '—' }} mm</el-descriptions-item>
          <el-descriptions-item label="车长">{{ detail.length_mm || '—' }} mm</el-descriptions-item>
          <el-descriptions-item label="动力">{{ detail.power_kw || '—' }} kW</el-descriptions-item>
          <el-descriptions-item label="扭矩">{{ detail.torque_nm || '—' }} N·m</el-descriptions-item>
          <el-descriptions-item label="电池">{{ detail.specification?.battery_capacity_kwh || '—' }} kWh</el-descriptions-item>
          <el-descriptions-item label="快充">{{ detail.specification?.fast_charge_minutes || '—' }} 分钟</el-descriptions-item>
          <el-descriptions-item label="智能驾驶">{{ detail.smart_driving_level || '—' }}</el-descriptions-item>
          <el-descriptions-item label="驱动">{{ detail.drive_type || '—' }}</el-descriptions-item>
          <el-descriptions-item label="座位材质">{{ detail.specification?.seat_material || '—' }}</el-descriptions-item>
        </el-descriptions>
      </div>
    </el-dialog>

    <el-dialog v-model="compareVisible" title="车型对比" width="900px">
      <div v-if="compareResult.length" class="compare-dialog-grid">
        <div v-for="car in compareResult" :key="car.id" class="compare-dialog-card">
          <span class="car-brand">{{ car.brand_name }}</span>
          <h3>{{ car.name }}</h3>
          <div class="price-line">{{ formatPrice(car.price_min) }} - {{ formatPrice(car.price_max) }} 万</div>
          <dl>
            <dt>能源类型</dt><dd>{{ car.energy_type }}</dd>
            <dt>车型</dt><dd>{{ car.car_type }}</dd>
            <dt>续航</dt><dd>{{ car.range_km || '—' }} km</dd>
            <dt>轴距</dt><dd>{{ car.wheelbase_mm || '—' }} mm</dd>
            <dt>动力</dt><dd>{{ car.power_kw || '—' }} kW</dd>
            <dt>智能驾驶</dt><dd>{{ car.smart_driving_level || '—' }}</dd>
          </dl>
        </div>
      </div>
    </el-dialog>
  </div>
</template>
<script setup lang="ts">
import { computed, onMounted, reactive, ref } from 'vue'
import { Search } from '@element-plus/icons-vue'
import { ElMessage } from 'element-plus'
import { api, apiErrorMessage } from '../api/client'
import type { ApiResponse, Brand, CarDetail, CarListItem, CarListResult } from '../api/types'

const cars = ref<CarListItem[]>([])
const brands = ref<Brand[]>([])
const total = ref(0)
const page = ref(1)
const pageSize = 12
const loading = ref(false)
const favoriteIds = ref<Set<number>>(new Set())
const selectedCars = ref<CarListItem[]>([])
const detail = ref<CarDetail | null>(null)
const detailVisible = ref(false)
const compareVisible = ref(false)
const compareResult = ref<CarDetail[]>([])

const filters = reactive<{
  keyword: string
  brand_id: number | null
  energy_type: string
  car_type: string
  min_price: number | null
  max_price: number | null
}>({
  keyword: '',
  brand_id: null,
  energy_type: '',
  car_type: '',
  min_price: null,
  max_price: null,
})

const energyTypes = ['纯电', '插电混动', '燃油']
const carTypes = ['轿车', 'SUV', 'MPV', '跑车', '皮卡']
const selectedIds = computed(() => selectedCars.value.map((item) => item.id))

onMounted(async () => {
  await Promise.all([loadBrands(), loadFavorites(), loadCars()])
})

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
    favoriteIds.value = new Set(response.data.data.map((item) => item.id))
  } catch {
    favoriteIds.value = new Set()
  }
}

async function loadCars() {
  loading.value = true
  try {
    const response = await api.get<ApiResponse<CarListResult>>('/cars', {
      params: {
        keyword: filters.keyword || undefined,
        brand_id: filters.brand_id || undefined,
        energy_type: filters.energy_type || undefined,
        car_type: filters.car_type || undefined,
        min_price: filters.min_price ?? undefined,
        max_price: filters.max_price ?? undefined,
        page: page.value,
        page_size: pageSize,
      },
    })
    cars.value = response.data.data.items
    total.value = response.data.data.total
  } catch (error) {
    ElMessage.error(apiErrorMessage(error))
  } finally {
    loading.value = false
  }
}

function search() {
  page.value = 1
  loadCars()
}

function clearFilters() {
  filters.keyword = ''
  filters.brand_id = null
  filters.energy_type = ''
  filters.car_type = ''
  filters.min_price = null
  filters.max_price = null
  search()
}

async function toggleFavorite(car: CarListItem) {
  try {
    if (favoriteIds.value.has(car.id)) {
      await api.delete(`/users/favorites/${car.id}`)
      const next = new Set(favoriteIds.value)
      next.delete(car.id)
      favoriteIds.value = next
      ElMessage.success('已取消收藏')
    } else {
      await api.post(`/users/favorites/${car.id}`)
      favoriteIds.value = new Set([...favoriteIds.value, car.id])
      ElMessage.success('已加入收藏')
    }
  } catch (error) {
    ElMessage.error(apiErrorMessage(error))
  }
}

function handleCompareChange(car: CarListItem, checked: string | number | boolean) {
  toggleCompare(car, Boolean(checked))
}

function toggleCompare(car: CarListItem, checked: boolean) {
  if (checked) {
    if (selectedCars.value.length >= 3) {
      ElMessage.warning('最多同时对比 3 款车型')
      return
    }
    selectedCars.value = [...selectedCars.value, car]
  } else {
    selectedCars.value = selectedCars.value.filter((item) => item.id !== car.id)
  }
}

async function openDetail(carId: number) {
  try {
    const response = await api.get<ApiResponse<CarDetail>>(`/cars/${carId}`)
    detail.value = response.data.data
    detailVisible.value = true
  } catch (error) {
    ElMessage.error(apiErrorMessage(error))
  }
}

async function openCompare() {
  try {
    const response = await api.post<ApiResponse<{ cars: CarDetail[] }>>('/cars/compare', {
      car_ids: selectedIds.value,
    })
    compareResult.value = response.data.data.cars
    compareVisible.value = true
  } catch (error) {
    ElMessage.error(apiErrorMessage(error))
  }
}

function formatPrice(value: string | number) {
  return Number(value).toFixed(2).replace(/\.00$/, '')
}
</script>
