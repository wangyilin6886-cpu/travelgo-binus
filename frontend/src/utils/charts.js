// =====================================================================
// utils/charts.js —— 图表组件（ECharts + vue-echarts）
// ECharts 是画图表的库；vue-echarts 把它包装成 Vue 组件 <VChart :option="..." />。
// ECharts 很大，按需注册只用到的部分，打包出来的文件更小：
//   折线图（Dashboard 收入趋势）、柱状图（报表月收入）、饼图（收入构成），
//   以及坐标轴、悬停提示、图例、标题这些配件。
// Dashboard 和报表页都从这里导入 VChart，注册只做一次。
// =====================================================================

import { use } from 'echarts/core'
import { CanvasRenderer } from 'echarts/renderers'          // 用 canvas 画图
import { LineChart, BarChart, PieChart } from 'echarts/charts'
import { GridComponent, TooltipComponent, LegendComponent, TitleComponent } from 'echarts/components'
import VChart from 'vue-echarts'

use([CanvasRenderer, LineChart, BarChart, PieChart, GridComponent, TooltipComponent, LegendComponent, TitleComponent])

export default VChart

// 三种产品在所有图表里用同一组颜色，看图时一眼对得上
export const SERIES_COLORS = { flights: '#409eff', hotels: '#67c23a', packages: '#e6a23c' }
