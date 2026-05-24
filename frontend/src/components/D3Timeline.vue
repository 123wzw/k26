<template>
  <div class="timeline-container">
    <div ref="timelineSvg" class="timeline-svg"></div>
    <div v-if="loading" class="loading-overlay">
      <el-spinner size="40" />
    </div>
  </div>
</template>

<script setup>
import { ref, onMounted, watch, nextTick } from 'vue'
import * as d3 from 'd3'
import { useTimelineStore } from '../stores/timeline'
import { storeToRefs } from 'pinia'

const timelineStore = useTimelineStore()
const { events, selectedEvent, loading, selectedPerson } = storeToRefs(timelineStore)
const { selectEvent } = timelineStore

const timelineSvg = ref(null)
let svg = null
let tooltip = null

const eventColors = {
  'life_event': '#4CAF50',
  'appointment': '#2196F3',
  'battle': '#F44336',
  'publication': '#9C27B0',
  'meeting': '#FF9800',
  'death': '#607D8B',
  'default': '#795548'
}

function parseDate(dateStr) {
  if (!dateStr) return null
  
  const bcMatch = dateStr.match(/^(-?\d+)年?$/)
  if (bcMatch) {
    return new Date(parseInt(bcMatch[1]), 0, 1)
  }
  
  const fullDate = new Date(dateStr)
  if (!isNaN(fullDate.getTime())) {
    return fullDate
  }
  
  const yearMatch = dateStr.match(/(\d{4})/)
  if (yearMatch) {
    return new Date(parseInt(yearMatch[1]), 0, 1)
  }
  
  return null
}

function getEventColor(eventType) {
  return eventColors[eventType] || eventColors['default']
}

function createTooltip() {
  tooltip = d3.select('body')
    .append('div')
    .attr('class', 'timeline-tooltip')
    .style('position', 'absolute')
    .style('background', 'rgba(50, 50, 50, 0.95)')
    .style('color', 'white')
    .style('padding', '12px')
    .style('border-radius', '8px')
    .style('font-size', '13px')
    .style('pointer-events', 'none')
    .style('opacity', 0)
    .style('transition', 'opacity 0.2s')
    .style('z-index', 1000)
    .style('box-shadow', '0 4px 12px rgba(0,0,0,0.3)')
}

function showTooltip(event, d, x, y) {
  let html = `<div style="font-weight: bold; font-size: 14px; margin-bottom: 8px;">${d.title}</div>`
  
  if (d.eventDate) {
    html += `<div style="margin-bottom: 4px;"><strong>时间：</strong>${d.eventDate}</div>`
  }
  if (d.location) {
    html += `<div style="margin-bottom: 4px;"><strong>地点：</strong>${d.location}</div>`
  }
  if (d.role) {
    html += `<div style="margin-bottom: 4px;"><strong>角色：</strong>${d.role}</div>`
  }
  if (d.description) {
    html += `<div style="margin-top: 8px; padding-top: 8px; border-top: 1px solid rgba(255,255,255,0.2);">${d.description}</div>`
  }
  
  tooltip
    .html(html)
    .style('left', (x + 15) + 'px')
    .style('top', (y - 10) + 'px')
    .style('opacity', 1)
}

function hideTooltip() {
  tooltip.style('opacity', 0)
}

function drawTimeline() {
  if (!timelineSvg.value || events.value.length === 0) return

  const container = timelineSvg.value
  const width = container.clientWidth
  const height = Math.max(200, events.value.length * 60 + 100)
  const margin = { top: 40, right: 50, bottom: 40, left: 80 }

  d3.select(container).selectAll('*').remove()

  svg = d3.select(container)
    .append('svg')
    .attr('width', width)
    .attr('height', height)

  const validEvents = events.value
    .map(d => ({ ...d, parsedDate: parseDate(d.eventDate) }))
    .filter(d => d.parsedDate !== null)

  if (validEvents.length === 0) {
    svg.append('text')
      .attr('x', width / 2)
      .attr('y', height / 2)
      .attr('text-anchor', 'middle')
      .style('fill', '#999')
      .style('font-size', '14px')
      .text('暂无有效的时间事件数据')
    return
  }

  validEvents.sort((a, b) => a.parsedDate - b.parsedDate)

  const xScale = d3.scaleTime()
    .domain(d3.extent(validEvents, d => d.parsedDate))
    .range([margin.left, width - margin.right])
    .nice()

  const yPositions = validEvents.map((_, i) => margin.top + i * 60 + 30)

  const defs = svg.append('defs')
  const gradient = defs.append('linearGradient')
    .attr('id', 'timelineGradient')
    .attr('x1', '0%')
    .attr('y1', '0%')
    .attr('x2', '100%')
    .attr('y2', '0%')
  
  gradient.append('stop').attr('offset', '0%').attr('stop-color', '#667eea')
  gradient.append('stop').attr('offset', '100%').attr('stop-color', '#764ba2')

  svg.append('g')
    .attr('class', 'x-axis')
    .attr('transform', `translate(0, ${margin.top})`)
    .call(
      d3.axisTop(xScale)
        .ticks(Math.min(10, validEvents.length))
        .tickFormat(d => {
          const year = d.getFullYear()
          return year < 0 ? `${Math.abs(year)}年` : `${year}年`
        })
    )
    .selectAll('text')
    .style('font-size', '12px')
    .style('fill', '#666')

  svg.selectAll('.domain, .tick line')
    .style('stroke', '#ddd')

  svg.append('line')
    .attr('x1', margin.left)
    .attr('x2', width - margin.right)
    .attr('y1', height / 2)
    .attr('y2', height / 2)
    .attr('stroke', 'url(#timelineGradient)')
    .attr('stroke-width', 3)
    .attr('stroke-linecap', 'round')

  const eventGroups = svg.selectAll('.event-group')
    .data(validEvents)
    .enter()
    .append('g')
    .attr('class', 'event-group')
    .attr('transform', (d, i) => `translate(${xScale(d.parsedDate)}, ${yPositions[i]})`)

  eventGroups.append('line')
    .attr('x1', 0)
    .attr('y1', (d, i) => yPositions[i] - (height / 2))
    .attr('x2', 0)
    .attr('y2', (d, i) => (yPositions[i] + 20) - (height / 2))
    .attr('stroke', '#ccc')
    .attr('stroke-width', 1)
    .attr('stroke-dasharray', '3,3')
    .attr('transform', (d, i) => `translate(0, ${height / 2 - yPositions[i]})`)

  eventGroups.append('circle')
    .attr('cx', 0)
    .attr('cy', 0)
    .attr('r', 12)
    .attr('fill', d => getEventColor(d.eventType))
    .attr('stroke', 'white')
    .attr('stroke-width', 3)
    .attr('cursor', 'pointer')
    .attr('transform', `translate(0, ${height / 2 - yPositions[0]})`)
    .style('transition', 'all 0.3s')
    .on('mouseover', function(event, d) {
      d3.select(this)
        .attr('r', 16)
        .attr('stroke', '#333')
      showTooltip(event, d, event.pageX, event.pageY)
    })
    .on('mousemove', function(event, d) {
      tooltip
        .style('left', (event.pageX + 15) + 'px')
        .style('top', (event.pageY - 10) + 'px')
    })
    .on('mouseout', function() {
      d3.select(this)
        .attr('r', 12)
        .attr('stroke', 'white')
      hideTooltip()
    })
    .on('click', function(event, d) {
      svg.selectAll('.event-circle-selected').remove()
      
      if (selectedEvent.value && selectedEvent.value.id === d.id) {
        timelineStore.clearSelection()
      } else {
        selectEvent(d)
        
        const idx = validEvents.findIndex(e => e.id === d.id)
        svg.append('circle')
          .attr('class', 'event-circle-selected')
          .attr('cx', xScale(d.parsedDate))
          .attr('cy', height / 2)
          .attr('r', 20)
          .attr('fill', 'none')
          .attr('stroke', '#ffd700')
          .attr('stroke-width', 3)
          .style('animation', 'pulse 1.5s infinite')
      }
    })

  eventGroups.append('text')
    .attr('x', 0)
    .attr('y', (d, i) => {
      const offset = height / 2 - yPositions[i]
      return i % 2 === 0 ? offset - 25 : offset + 35
    })
    .attr('text-anchor', 'middle')
    .attr('fill', '#333')
    .attr('font-size', '12px')
    .attr('font-weight', '500')
    .text(d => d.title.length > 12 ? d.title.substring(0, 12) + '...' : d.title)
    .attr('cursor', 'pointer')
    .on('mouseover', (event, d) => showTooltip(event, d, event.pageX, event.pageY))
    .on('mousemove', (event) => {
      tooltip
        .style('left', (event.pageX + 15) + 'px')
        .style('top', (event.pageY - 10) + 'px')
    })
    .on('mouseout', hideTooltip)

  const style = document.createElement('style')
  style.textContent = `
    @keyframes pulse {
      0% { r: 16; opacity: 1; }
      50% { r: 24; opacity: 0.5; }
      100% { r: 16; opacity: 1; }
    }
  `
  if (!document.querySelector('#timeline-styles')) {
    style.id = 'timeline-styles'
    document.head.appendChild(style)
  }
}

onMounted(() => {
  createTooltip()
  nextTick(() => {
    drawTimeline()
  })
})

watch(events, () => {
  nextTick(() => {
    drawTimeline()
  })
}, { deep: true })

watch(selectedPerson, () => {
  nextTick(() => {
    drawTimeline()
  })
})
</script>

<style scoped>
.timeline-container {
  position: relative;
  width: 100%;
  min-height: 300px;
  background: linear-gradient(135deg, #f5f7fa 0%, #c3cfe2 100%);
  border-radius: 12px;
  overflow: hidden;
  box-shadow: 0 4px 15px rgba(0, 0, 0, 0.1);
}

.timeline-svg {
  width: 100%;
  min-height: 300px;
  overflow-x: auto;
}

.loading-overlay {
  position: absolute;
  top: 0;
  left: 0;
  right: 0;
  bottom: 0;
  background: rgba(255, 255, 255, 0.8);
  display: flex;
  align-items: center;
  justify-content: center;
  z-index: 10;
}
</style>
