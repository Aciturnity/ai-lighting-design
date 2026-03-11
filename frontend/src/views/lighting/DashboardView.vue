<script setup lang="ts">
import { ref, onMounted, onUnmounted, nextTick, computed } from 'vue'
import { useRouter } from 'vue-router'
import * as echarts from 'echarts'
import request from '@/utils/request'

const router = useRouter()

const loading = ref(true)
const dateDay = ref('')
const dateYear = ref('')
const dateWeek = ref('')
const weekday = ['周日', '周一', '周二', '周三', '周四', '周五', '周六']

interface LightProduct {
  产品基础信息: {
    产品型号: string
    产品编号: string
    品牌: string
  }
  物理特性: {
    安装方式: string
  }
  光学特性: {
    光源种类: string
    额定光源功率: string
    总光通量: string
    光效: string
    色温: string
    显色指数: string
  }
  防护与寿命: {
    防护等级: string
  }
}

const products = ref<LightProduct[]>([])

const chartColors = ['#8bd46e', '#248ff7', '#fccb05', '#f5804d', '#00e9db', '#ff6b6b', '#4ecdc4', '#9b59b6']

const chart1Ref = ref<HTMLElement>()
const chart2Ref = ref<HTMLElement>()
const chart3Ref = ref<HTMLElement>()
const chart4Ref = ref<HTMLElement>()
const chart5Ref = ref<HTMLElement>()
const chart6Ref = ref<HTMLElement>()
const gauge1Ref = ref<HTMLElement>()
const gauge2Ref = ref<HTMLElement>()
const gauge3Ref = ref<HTMLElement>()

let charts: echarts.ECharts[] = []
let timing: ReturnType<typeof setInterval> | null = null

const timeFn = () => {
  timing = setInterval(() => {
    const now = new Date()
    dateDay.value = now.toLocaleTimeString('zh-CN', { hour: '2-digit', minute: '2-digit', second: '2-digit' })
    dateYear.value = now.toLocaleDateString('zh-CN', { year: 'numeric', month: '2-digit', day: '2-digit' })
    dateWeek.value = weekday[now.getDay()]
  }, 1000)
}

const fetchProductsData = async () => {
  try {
    const response = await request.get<LightProduct[]>('/dashboard/light-products')
    if (response.data && Array.isArray(response.data)) {
      products.value = response.data
      console.log('获取到产品数据:', products.value.length)
    }
  } catch (error) {
    console.error('获取产品数据失败:', error)
  } finally {
    loading.value = false
  }
}

const totalProducts = computed(() => products.value.length)

const brandDistribution = computed(() => {
  const brands: Record<string, number> = {}
  products.value.forEach(p => {
    const brand = p.产品基础信息?.品牌 || '未知'
    brands[brand] = (brands[brand] || 0) + 1
  })
  return Object.entries(brands)
    .map(([name, value]) => ({ name, value }))
    .sort((a, b) => b.value - a.value)
    .slice(0, 8)
})

const cctDistribution = computed(() => {
  const ccts: Record<string, number> = {
    '暖光(<3300K)': 0,
    '中性光(3300-5300K)': 0,
    '冷白光(5300-6500K)': 0,
    '日光(>6500K)': 0
  }
  products.value.forEach(p => {
    const cct = parseFloat(p.光学特性?.色温 || '0')
    if (cct > 0) {
      if (cct < 3300) ccts['暖光(<3300K)']++
      else if (cct < 5300) ccts['中性光(3300-5300K)']++
      else if (cct < 6500) ccts['冷白光(5300-6500K)']++
      else ccts['日光(>6500K)']++
    }
  })
  return Object.entries(ccts).map(([name, value]) => ({ name, value }))
})

const powerDistribution = computed(() => {
  const powers: Record<string, number> = {
    '超低功率(≤5W)': 0,
    '低功率(5-15W)': 0,
    '中功率(15-30W)': 0,
    '高功率(30-60W)': 0,
    '超高功率(>60W)': 0
  }
  products.value.forEach(p => {
    const power = parseFloat(p.光学特性?.额定光源功率 || '0')
    if (power > 0) {
      if (power <= 5) powers['超低功率(≤5W)']++
      else if (power <= 15) powers['低功率(5-15W)']++
      else if (power <= 30) powers['中功率(15-30W)']++
      else if (power <= 60) powers['高功率(30-60W)']++
      else powers['超高功率(>60W)']++
    }
  })
  return Object.entries(powers).map(([name, value]) => ({ name, value }))
})

const ipDistribution = computed(() => {
  const ips: Record<string, number> = {}
  products.value.forEach(p => {
    const ip = p.防护与寿命?.防护等级 || '未知'
    if (ip && ip !== '未知') {
      ips[ip] = (ips[ip] || 0) + 1
    }
  })
  return Object.entries(ips)
    .map(([name, value]) => ({ name, value }))
    .sort((a, b) => b.value - a.value)
    .slice(0, 6)
})

const installMethodDistribution = computed(() => {
  const methods: Record<string, number> = {}
  products.value.forEach(p => {
    const method = p.物理特性?.安装方式 || '未知'
    if (method && method !== '未知') {
      methods[method] = (methods[method] || 0) + 1
    }
  })
  return Object.entries(methods)
    .map(([name, value]) => ({ name, value }))
    .sort((a, b) => b.value - a.value)
    .slice(0, 6)
})

const lightSourceDistribution = computed(() => {
  const sources: Record<string, number> = {}
  products.value.forEach(p => {
    const source = p.光学特性?.光源种类 || '未知'
    if (source && source !== '未知') {
      sources[source] = (sources[source] || 0) + 1
    }
  })
  return Object.entries(sources)
    .map(([name, value]) => ({ name, value }))
    .sort((a, b) => b.value - a.value)
})

const avgEfficiency = computed(() => {
  const validProducts = products.value.filter(p => {
    const eff = parseFloat(p.光学特性?.光效 || '0')
    return eff > 0
  })
  if (validProducts.length === 0) return 0
  const sum = validProducts.reduce((acc, p) => acc + parseFloat(p.光学特性?.光效 || '0'), 0)
  return Math.round(sum / validProducts.length)
})

const avgCri = computed(() => {
  const validProducts = products.value.filter(p => {
    const cri = parseFloat(p.光学特性?.显色指数 || '0')
    return cri > 0
  })
  if (validProducts.length === 0) return 0
  const sum = validProducts.reduce((acc, p) => acc + parseFloat(p.光学特性?.显色指数 || '0'), 0)
  return Math.round(sum / validProducts.length)
})

const avgPower = computed(() => {
  const validProducts = products.value.filter(p => {
    const power = parseFloat(p.光学特性?.额定光源功率 || '0')
    return power > 0
  })
  if (validProducts.length === 0) return 0
  const sum = validProducts.reduce((acc, p) => acc + parseFloat(p.光学特性?.额定光源功率 || '0'), 0)
  return Math.round(sum / validProducts.length * 10) / 10
})

const efficiencyDistribution = computed(() => {
  const effs: Record<string, number> = {
    '低效(<50)': 0,
    '中效(50-80)': 0,
    '高效(80-120)': 0,
    '超高效(>120)': 0
  }
  products.value.forEach(p => {
    const eff = parseFloat(p.光学特性?.光效 || '0')
    if (eff > 0) {
      if (eff < 50) effs['低效(<50)']++
      else if (eff < 80) effs['中效(50-80)']++
      else if (eff < 120) effs['高效(80-120)']++
      else effs['超高效(>120)']++
    }
  })
  return Object.entries(effs).map(([name, value]) => ({ name, value }))
})

const createBarChart = (container: HTMLElement | undefined, data: Array<{ name: string; value: number }> = []) => {
  if (!container) return null
  const chart = echarts.init(container)
  const chartData = data.length > 0 ? data : [
    { name: 'OPPLE', value: 580 }, { name: 'PHILIPS', value: 420 }, { name: 'OSRAM', value: 380 },
    { name: 'PANASONIC', value: 290 }, { name: 'GE', value: 210 }, { name: 'CREE', value: 180 }
  ]
  const option = {
    tooltip: { trigger: 'axis', backgroundColor: 'rgba(0, 20, 40, 0.95)', borderColor: '#49bcf7', textStyle: { color: '#fff' }, axisPointer: { type: 'shadow' } },
    grid: { left: '3%', right: '8%', bottom: '3%', top: '8%', containLabel: true },
    xAxis: { type: 'value', axisLabel: { color: 'rgba(255,255,255,.6)', fontSize: 11 }, axisLine: { lineStyle: { color: 'rgba(255,255,255,.1)' }, show: true }, splitLine: { lineStyle: { color: 'rgba(255,255,255,.1)' } } },
    yAxis: { type: 'category', data: chartData.map(d => d.name).reverse(), axisLabel: { color: 'rgba(255,255,255,.6)', fontSize: 11 }, axisLine: { lineStyle: { color: 'rgba(255,255,255,.1)' }, show: true }, axisTick: { show: false } },
    series: [{ type: 'bar', data: chartData.map(d => d.value).reverse(), barWidth: '50%', itemStyle: { color: new echarts.graphic.LinearGradient(0, 0, 1, 0, [{ offset: 0, color: '#03c893' }, { offset: 1, color: '#0091ff' }]), borderRadius: [0, 4, 4, 0] } }]
  }
  chart.setOption(option)
  charts.push(chart)
  return chart
}

const createPieChart = (container: HTMLElement | undefined, data: Array<{ name: string; value: number }> = [], isRose: boolean = false) => {
  if (!container) return null
  const chart = echarts.init(container)
  const chartData = data.filter(d => d.value > 0)
  const option = {
    tooltip: { trigger: 'item', formatter: '{b}: {c} ({d}%)', backgroundColor: 'rgba(0, 20, 40, 0.95)', borderColor: '#49bcf7', textStyle: { color: '#fff' } },
    legend: { type: 'scroll', orient: 'vertical', right: 5, top: 'center', data: chartData.map(d => d.name), textStyle: { color: 'rgba(255,255,255,.6)', fontSize: 10 }, itemWidth: 10, itemHeight: 10 },
    color: chartColors,
    series: [{ type: 'pie', radius: isRose ? ['30%', '60%'] : ['40%', '65%'], center: ['35%', '50%'], avoidLabelOverlap: false, roseType: isRose ? 'radius' : undefined, itemStyle: { borderRadius: 4, borderColor: 'rgba(0,0,0,0.3)', borderWidth: 2 }, label: { show: false }, emphasis: { label: { show: true, fontSize: 12, fontWeight: 'bold', color: '#fff' }, itemStyle: { shadowBlur: 10, shadowOffsetX: 0, shadowColor: 'rgba(0, 0, 0, 0.5)' } }, data: chartData }]
  }
  chart.setOption(option)
  charts.push(chart)
  return chart
}

const createGaugeChart = (container: HTMLElement | undefined, value: number, max: number, title: string, color: string) => {
  if (!container) return null
  const chart = echarts.init(container)
  const option = {
    series: [{
      type: 'gauge',
      startAngle: 200,
      endAngle: -20,
      min: 0,
      max: max,
      splitNumber: 5,
      itemStyle: { color: color },
      progress: { show: true, width: 12 },
      pointer: { show: false },
      axisLine: { lineStyle: { width: 12, color: [[1, 'rgba(255,255,255,.1)']] } },
      axisTick: { show: false },
      splitLine: { show: false },
      axisLabel: { show: false },
      anchor: { show: false },
      title: { show: true, offsetCenter: [0, '70%'], fontSize: 12, color: 'rgba(255,255,255,.6)' },
      detail: { valueAnimation: true, fontSize: 20, fontWeight: 'bold', offsetCenter: [0, '0%'], formatter: '{value}', color: '#fff' },
      data: [{ value: value, name: title }]
    }]
  }
  chart.setOption(option)
  charts.push(chart)
  return chart
}

const createLineChart = (container: HTMLElement | undefined, data: Array<{ name: string; value: number }> = []) => {
  if (!container) return null
  const chart = echarts.init(container)
  const chartData = data.filter(d => d.value > 0)
  const option = {
    tooltip: { trigger: 'axis', backgroundColor: 'rgba(0, 20, 40, 0.95)', borderColor: '#49bcf7', textStyle: { color: '#fff' } },
    grid: { left: '3%', right: '4%', bottom: '3%', top: '10%', containLabel: true },
    xAxis: { type: 'category', boundaryGap: false, data: chartData.map(d => d.name), axisLabel: { color: 'rgba(255,255,255,.6)', fontSize: 10, rotate: 15 }, axisLine: { lineStyle: { color: 'rgba(255,255,255,.1)' } } },
    yAxis: { type: 'value', axisLabel: { color: 'rgba(255,255,255,.6)', fontSize: 10 }, axisLine: { show: false }, splitLine: { lineStyle: { color: 'rgba(255,255,255,.1)' } } },
    series: [{
      type: 'line',
      smooth: true,
      symbol: 'circle',
      symbolSize: 6,
      data: chartData.map(d => d.value),
      lineStyle: { color: '#e4e47e', width: 2 },
      areaStyle: { color: new echarts.graphic.LinearGradient(0, 0, 0, 1, [{ offset: 0, color: 'rgba(228, 228, 126, .3)' }, { offset: 1, color: 'rgba(228, 228, 126, 0)' }]) },
      itemStyle: { color: '#e4e47e' }
    }]
  }
  chart.setOption(option)
  charts.push(chart)
  return chart
}

const createStackedBarChart = (container: HTMLElement | undefined, data: Array<{ name: string; value: number }> = []) => {
  if (!container) return null
  const chart = echarts.init(container)
  const chartData = data.filter(d => d.value > 0)
  const option = {
    tooltip: { trigger: 'axis', backgroundColor: 'rgba(0, 20, 40, 0.95)', borderColor: '#49bcf7', textStyle: { color: '#fff' }, axisPointer: { type: 'shadow' } },
    grid: { left: '3%', right: '4%', bottom: '3%', top: '10%', containLabel: true },
    xAxis: { type: 'category', data: chartData.map(d => d.name), axisLabel: { color: 'rgba(255,255,255,.6)', fontSize: 11 }, axisLine: { lineStyle: { color: 'rgba(255,255,255,.1)' } } },
    yAxis: { type: 'value', axisLabel: { color: 'rgba(255,255,255,.6)', fontSize: 10 }, axisLine: { show: false }, splitLine: { lineStyle: { color: 'rgba(255,255,255,.1)' } } },
    series: [{
      type: 'bar',
      barWidth: '40%',
      data: chartData.map((d, i) => ({
        value: d.value,
        itemStyle: {
          color: new echarts.graphic.LinearGradient(0, 0, 0, 1, [
            { offset: 0, color: chartColors[i % chartColors.length] },
            { offset: 1, color: chartColors[(i + 1) % chartColors.length] }
          ]),
          borderRadius: [4, 4, 0, 0]
        }
      }))
    }]
  }
  chart.setOption(option)
  charts.push(chart)
  return chart
}

const initCharts = async () => {
  await nextTick()
  createBarChart(chart1Ref.value, brandDistribution.value)
  createPieChart(chart2Ref.value, cctDistribution.value)
  createLineChart(chart3Ref.value, powerDistribution.value)
  createStackedBarChart(chart4Ref.value, efficiencyDistribution.value)
  createPieChart(chart5Ref.value, ipDistribution.value, true)
  createPieChart(chart6Ref.value, lightSourceDistribution.value)
  createGaugeChart(gauge1Ref.value, avgEfficiency.value, 200, 'lm/W', '#8bd46e')
  createGaugeChart(gauge2Ref.value, avgCri.value, 100, 'CRI', '#fccb05')
  createGaugeChart(gauge3Ref.value, Math.min(avgPower.value, 100), 100, 'W', '#248ff7')
}

const handleResize = () => {
  charts.forEach(chart => chart && chart.resize())
}

const goHome = () => {
  router.push('/')
}

onMounted(async () => {
  timeFn()
  await fetchProductsData()
  await nextTick()
  initCharts()
  window.addEventListener('resize', handleResize)
})

onUnmounted(() => {
  if (timing) clearInterval(timing)
  window.removeEventListener('resize', handleResize)
  charts.forEach(chart => chart && chart.dispose())
  charts = []
})
</script>

<template>
  <div class="dashboard-container">
    <div class="loading" v-if="loading">
      <div class="loadbox">
        <div class="loading-spinner"></div>
        <p>数据加载中...</p>
      </div>
    </div>
    
    <div class="head">
      <button class="back-btn" @click="goHome">
        <span class="back-icon">←</span>
        返回首页
      </button>
      <h1>智能灯光产品数据分析大屏</h1>
      <div class="time">{{ dateYear }} {{ dateWeek }} {{ dateDay }}</div>
    </div>
    
    <div class="mainbox">
      <ul class="clearfix">
        <li>
          <div class="boxall" style="height: calc(50% - .15rem)">
            <div class="alltitle">品牌分布TOP8</div>
            <div class="boxnav" ref="chart1Ref"></div>
          </div>
          <div class="boxall" style="height: calc(50% - .15rem)">
            <div class="alltitle">色温分布</div>
            <div class="boxnav" ref="chart2Ref"></div>
          </div>
        </li>
        
        <li>
          <div class="boxall" style="height: calc(25% - .15rem)">
            <ul class="row h100 clearfix">
              <li class="col-4">
                <div class="sqzs h100">
                  <p>产品总数</p>
                  <h1><span>{{ totalProducts }}</span>款</h1>
                </div>
              </li>
              <li class="col-8">
                <ul class="row h100 clearfix">
                  <li class="col-4">
                    <div class="tit01">平均光效</div>
                    <div class="piebox" ref="gauge1Ref"></div>
                  </li>
                  <li class="col-4">
                    <div class="tit01">平均显指</div>
                    <div class="piebox" ref="gauge2Ref"></div>
                  </li>
                  <li class="col-4">
                    <div class="tit01">平均功率</div>
                    <div class="piebox" ref="gauge3Ref"></div>
                  </li>
                </ul>
              </li>
            </ul>
          </div>
          
          <div class="boxall" style="height: calc(37.5% - .15rem)">
            <div class="alltitle">功率分布趋势</div>
            <div class="boxnav" ref="chart3Ref"></div>
          </div>
          
          <div class="boxall" style="height: calc(37.5% - .15rem)">
            <div class="alltitle">光效分布</div>
            <div class="boxnav" ref="chart4Ref"></div>
          </div>
        </li>
        
        <li>
          <div class="boxall" style="height: calc(33.333% - .15rem)">
            <div class="alltitle">防护等级分布</div>
            <div class="boxnav" ref="chart5Ref"></div>
          </div>
          
          <div class="boxall" style="height: calc(33.333% - .15rem)">
            <div class="alltitle">安装方式统计</div>
            <div class="boxnav">
              <table>
                <thead>
                  <tr>
                    <th>排名</th>
                    <th>安装方式</th>
                    <th>数量</th>
                    <th>占比</th>
                  </tr>
                </thead>
                <tbody>
                  <tr v-for="(item, index) in installMethodDistribution" :key="index">
                    <td>{{ index + 1 }}</td>
                    <td>{{ item.name }}</td>
                    <td>{{ item.value }}</td>
                    <td>{{ totalProducts > 0 ? ((item.value / totalProducts) * 100).toFixed(1) + '%' : '0%' }}</td>
                  </tr>
                </tbody>
              </table>
            </div>
          </div>
          
          <div class="boxall" style="height: calc(33.333% - .15rem)">
            <div class="alltitle">光源类型分布</div>
            <div class="boxnav" ref="chart6Ref"></div>
          </div>
        </li>
      </ul>
    </div>
  </div>
</template>

<style scoped>
* {
  -webkit-box-sizing: border-box;
  -moz-box-sizing: border-box;
  box-sizing: border-box;
}

.dashboard-container {
  position: fixed;
  top: 0;
  left: 0;
  width: 100vw;
  height: 100vh;
  overflow: hidden;
  background: #000d4a url('@/assets/dashboard/bg.jpg') center center;
  background-size: cover;
  color: #fff;
  font-size: 14px;
}

.loading {
  position: fixed;
  left: 0;
  top: 0;
  font-size: 16px;
  z-index: 100000000;
  width: 100%;
  height: 100%;
  background: #1a1a1c;
  text-align: center;
  display: flex;
  align-items: center;
  justify-content: center;
}

.loadbox {
  position: absolute;
  width: 160px;
  height: 150px;
  color: #324e93;
  left: 50%;
  top: 50%;
  margin-top: -100px;
  margin-left: -75px;
}

.loading-spinner {
  width: 40px;
  height: 40px;
  border: 3px solid rgba(73, 188, 247, 0.2);
  border-top-color: #49bcf7;
  border-radius: 50%;
  animation: spin 1s linear infinite;
  margin: 10px auto;
}

@keyframes spin {
  to { transform: rotate(360deg); }
}

.loadbox p {
  color: #49bcf7;
  font-size: 14px;
  margin-top: 10px;
}

.head {
  height: 80px;
  background: url('@/assets/dashboard/head_bg.png') no-repeat center center;
  background-size: 100% 100%;
  position: relative;
  display: flex;
  align-items: center;
  justify-content: center;
}

.back-btn {
  position: absolute;
  left: 20px;
  top: 50%;
  transform: translateY(-50%);
  display: flex;
  align-items: center;
  gap: 5px;
  padding: 8px 16px;
  background: rgba(73, 188, 247, 0.2);
  border: 1px solid rgba(73, 188, 247, 0.5);
  border-radius: 4px;
  color: #49bcf7;
  font-size: 14px;
  cursor: pointer;
  transition: all 0.3s ease;
}

.back-btn:hover {
  background: rgba(73, 188, 247, 0.4);
  border-color: #49bcf7;
}

.back-icon {
  font-size: 16px;
}

.head h1 {
  color: #fff;
  text-align: center;
  font-size: 28px;
  line-height: 70px;
  letter-spacing: 4px;
}

.time {
  position: absolute;
  right: 20px;
  top: 0;
  line-height: 60px;
  color: rgba(255, 255, 255, .7);
  font-size: 16px;
  font-family: 'Courier New', monospace;
}

.mainbox {
  padding: 15px 20px 0;
  height: calc(100% - 80px);
}

.mainbox > ul {
  margin-left: -10px;
  margin-right: -10px;
  height: 100%;
  list-style: none;
}

.mainbox > ul > li {
  float: left;
  padding: 0 10px;
  height: 100%;
  width: 30%;
}

.mainbox > ul > li:nth-child(2) {
  width: 40%;
}

.clearfix:after,
.clearfix:before {
  display: table;
  content: " ";
}

.clearfix:after {
  clear: both;
}

.boxall {
  padding: 0 15px 15px;
  background: rgba(6, 48, 109, .5);
  position: relative;
  margin-bottom: 15px;
  z-index: 10;
  border: 1px solid rgba(73, 188, 247, 0.3);
  border-radius: 4px;
}

.boxall::before {
  content: '';
  position: absolute;
  top: 0;
  left: 0;
  right: 0;
  height: 1px;
  background: linear-gradient(90deg, transparent, #49bcf7, transparent);
}

.alltitle {
  font-size: 16px;
  color: #fff;
  line-height: 40px;
  position: relative;
  padding-left: 12px;
}

.alltitle:before {
  position: absolute;
  height: 16px;
  width: 4px;
  background: #49bcf7;
  border-radius: 5px;
  content: "";
  left: 0;
  top: 50%;
  margin-top: -8px;
}

.boxnav {
  height: calc(100% - 40px);
}

.row > li {
  float: left;
  height: 100%;
  list-style: none;
}

.col-4 {
  width: 33.33333%;
}

.col-8 {
  width: 66.66667%;
}

.h100 {
  height: 100%;
}

.tit01 {
  text-align: center;
  color: white;
  font-size: 13px;
  padding: 15px 0 5px 0;
}

.piebox {
  height: calc(100% - 35px);
  position: relative;
}

.piebox:before {
  width: 50px;
  height: 50px;
  content: "";
  border: 1px solid #49bcf7;
  border-radius: 50%;
  position: absolute;
  left: 50%;
  top: 50%;
  margin-left: -25px;
  margin-top: -25px;
  opacity: .7;
}

.sqzs {
  margin-right: 15px;
  display: flex;
  flex-direction: column;
  justify-content: center;
  align-items: center;
  height: 100%;
}

.sqzs p {
  padding: 10px 0;
  font-size: 16px;
  color: rgba(255, 255, 255, .7);
}

.sqzs h1 {
  display: flex;
  align-items: center;
  color: #fef000;
  font-weight: normal;
  letter-spacing: 2px;
  font-size: 18px;
}

.sqzs h1 span {
  font-size: 42px;
  font-family: Impact, 'Arial Black', sans-serif;
  margin-right: 5px;
}

table {
  width: 100%;
  text-align: center;
  border-collapse: collapse;
}

table th {
  font-size: 12px;
  background: rgba(0, 0, 0, .2);
  color: #fff;
  padding: 8px 0;
}

table td {
  font-size: 12px;
  color: rgba(255, 255, 255, .7);
}

table th,
table td {
  border-bottom: 1px solid rgba(255, 255, 255, .1);
  padding: 8px 0;
}

table tbody tr:hover {
  background: rgba(73, 188, 247, 0.1);
}
</style>
