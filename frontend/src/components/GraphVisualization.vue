<template>
  <div class="graph-container">
    <div ref="graphSvg" class="graph-svg"></div>
    <div class="graph-legend">
      <div class="legend-item">
        <span class="legend-dot person"></span>
        <span>人物</span>
      </div>
      <div class="legend-item">
        <span class="legend-dot location"></span>
        <span>地点</span>
      </div>
      <div class="legend-item">
        <span class="legend-dot official"></span>
        <span>官职</span>
      </div>
      <div class="legend-item">
        <span class="legend-dot event"></span>
        <span>事件</span>
      </div>
    </div>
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
import { apolloClient } from '../apollo'
import gql from 'graphql-tag'

const timelineStore = useTimelineStore()
const { highlightedEntities, selectedEvent, selectedPerson } = storeToRefs(timelineStore)

const graphSvg = ref(null)
const loading = ref(false)
let svg = null
let simulation = null
let tooltip = null

const nodeColors = {
  'PERSON': '#4CAF50',
  'LOCATION': '#2196F3',
  'OFFICIAL_TITLE': '#9C27B0',
  'EVENT': '#FF9800',
  'DOCUMENT': '#607D8B',
  'default': '#795548'
}

const GET_RELATED_ENTITIES = gql`
  query GetRelatedEntities($entityType: String!, $entityName: String!) {
    relatedEntities(entityType: $entityType, entityName: $entityName) {
      id
      type
      name
      title
      relationship
      confidence
    }
  }
`

function createTooltip() {
  tooltip = d3.select('body')
    .append('div')
    .attr('class', 'graph-tooltip')
    .style('position', 'absolute')
    .style('background', 'rgba(50, 50, 50, 0.95)')
    .style('color', 'white')
    .style('padding', '10px')
    .style('border-radius', '6px')
    .style('font-size', '12px')
    .style('pointer-events', 'none')
    .style('opacity', 0)
    .style('transition', 'opacity 0.2s')
    .style('z-index', 1000)
}

async function fetchGraphData(personName) {
  if (!personName) return { nodes: [], links: [] }

  loading.value = true
  try {
    const response = await apolloClient.query({
      query: GET_RELATED_ENTITIES,
      variables: { entityType: 'PERSON', entityName: personName }
    })

    const related = response.data.relatedEntities || []
    
    const nodes = [
      { id: personName, type: 'PERSON', name: personName, fx: null, fy: null }
    ]
    
    const links = []
    
    related.forEach(rel => {
      const label = rel.name || rel.title
      if (label && !nodes.find(n => n.id === label)) {
        nodes.push({ 
          id: label, 
          type: rel.type, 
          name: rel.name, 
          title: rel.title,
          fx: null, 
          fy: null 
        })
      }
      
      if (label) {
        links.push({
          source: personName,
          target: label,
          type: rel.relationship,
          confidence: rel.confidence
        })
      }
    })

    loading.value = false
    return { nodes, links }
  } catch (e) {
    console.error('Error fetching graph data:', e)
    loading.value = false
    return { nodes: [], links: [] }
  }
}

function getNodeColor(type) {
  return nodeColors[type] || nodeColors['default']
}

function getNodeLabel(node) {
  return node.name || node.title || node.id
}

async function drawGraph() {
  if (!graphSvg.value) return

  const container = graphSvg.value
  const width = container.clientWidth
  const height = container.clientHeight

  d3.select(container).selectAll('*').remove()

  const graphData = await fetchGraphData(selectedPerson.value)
  
  if (graphData.nodes.length === 0) {
    svg = d3.select(container)
      .append('svg')
      .attr('width', width)
      .attr('height', height)
    
    svg.append('text')
      .attr('x', width / 2)
      .attr('y', height / 2)
      .attr('text-anchor', 'middle')
      .style('fill', '#999')
      .style('font-size', '14px')
      .text(selectedPerson.value ? '暂无关联实体数据' : '请选择人物查看知识图谱')
    return
  }

  svg = d3.select(container)
    .append('svg')
    .attr('width', width)
    .attr('height', height)
    .call(d3.zoom().scaleExtent([0.5, 3]).on('zoom', (event) => {
      g.attr('transform', event.transform)
    }))

  const g = svg.append('g')

  const defs = svg.append('defs')
  const arrowMarker = defs.append('marker')
    .attr('id', 'arrowhead')
    .attr('viewBox', '-0 -5 10 10')
    .attr('refX', 25)
    .attr('refY', 0)
    .attr('orient', 'auto')
    .attr('markerWidth', 6)
    .attr('markerHeight', 6)
  
  arrowMarker.append('path')
    .attr('d', 'M 0,-5 L 10,0 L 0,5')
    .attr('fill', '#999')

  simulation = d3.forceSimulation(graphData.nodes)
    .force('link', d3.forceLink(graphData.links).id(d => d.id).distance(120))
    .force('charge', d3.forceManyBody().strength(-300))
    .force('center', d3.forceCenter(width / 2, height / 2))
    .force('collision', d3.forceCollide().radius(40))

  const link = g.append('g')
    .selectAll('line')
    .data(graphData.links)
    .enter()
    .append('line')
    .attr('stroke', '#999')
    .attr('stroke-opacity', 0.6)
    .attr('stroke-width', d => Math.max(1, d.confidence * 3 || 1))
    .attr('marker-end', 'url(#arrowhead)')

  const linkLabel = g.append('g')
    .selectAll('text')
    .data(graphData.links)
    .enter()
    .append('text')
    .attr('font-size', '10px')
    .attr('fill', '#666')
    .attr('text-anchor', 'middle')
    .text(d => d.type ? d.type.replace(/_/g, ' ').substring(0, 10) : '')

  const node = g.append('g')
    .selectAll('circle')
    .data(graphData.nodes)
    .enter()
    .append('circle')
    .attr('r', d => d.id === selectedPerson.value ? 22 : 16)
    .attr('fill', d => getNodeColor(d.type))
    .attr('stroke', 'white')
    .attr('stroke-width', 2)
    .attr('cursor', 'pointer')
    .classed('highlighted', d => isHighlighted(d))
    .on('mouseover', function(event, d) {
      d3.select(this)
        .transition()
        .duration(200)
        .attr('r', d.id === selectedPerson.value ? 26 : 20)
      
      showTooltip(event, d, event.pageX, event.pageY)
    })
    .on('mousemove', function(event, d) {
      tooltip
        .style('left', (event.pageX + 15) + 'px')
        .style('top', (event.pageY - 10) + 'px')
    })
    .on('mouseout', function(event, d) {
      d3.select(this)
        .transition()
        .duration(200)
        .attr('r', d.id === selectedPerson.value ? 22 : 16)
      hideTooltip()
    })
    .call(d3.drag()
      .on('start', dragstarted)
      .on('drag', dragged)
      .on('end', dragended))

  const nodeLabel = g.append('g')
    .selectAll('text')
    .data(graphData.nodes)
    .enter()
    .append('text')
    .attr('dy', -25)
    .attr('text-anchor', 'middle')
    .attr('font-size', '11px')
    .attr('fill', '#333')
    .attr('font-weight', '500')
    .text(d => getNodeLabel(d))

  simulation.on('tick', () => {
    link
      .attr('x1', d => d.source.x)
      .attr('y1', d => d.source.y)
      .attr('x2', d => d.target.x)
      .attr('y2', d => d.target.y)

    linkLabel
      .attr('x', d => (d.source.x + d.target.x) / 2)
      .attr('y', d => (d.source.y + d.target.y) / 2)

    node
      .attr('cx', d => d.x)
      .attr('cy', d => d.y)

    nodeLabel
      .attr('x', d => d.x)
      .attr('y', d => d.y)
  })

  function dragstarted(event, d) {
    if (!event.active) simulation.alphaTarget(0.3).restart()
    d.fx = d.x
    d.fy = d.y
  }

  function dragged(event, d) {
    d.fx = event.x
    d.fy = event.y
  }

  function dragended(event, d) {
    if (!event.active) simulation.alphaTarget(0)
    d.fx = null
    d.fy = null
  }
}

function isHighlighted(node) {
  if (!highlightedEntities.value || highlightedEntities.value.length === 0) {
    return false
  }
  
  const label = node.name || node.title || node.id
  return highlightedEntities.value.some(e => 
    (e.name && e.name === label) || 
    (e.title && e.title === label)
  )
}

function showTooltip(event, d, x, y) {
  const label = getNodeLabel(d)
  let html = `<div style="font-weight: bold; margin-bottom: 4px;">${label}</div>`
  html += `<div>类型: ${d.type}</div>`
  
  tooltip
    .html(html)
    .style('left', (x + 15) + 'px')
    .style('top', (y - 10) + 'px')
    .style('opacity', 1)
}

function hideTooltip() {
  tooltip.style('opacity', 0)
}

function updateHighlights() {
  if (!svg) return
  
  svg.selectAll('circle')
    .classed('highlighted', d => isHighlighted(d))
    .transition()
    .duration(300)
    .attr('stroke-width', d => isHighlighted(d) ? 4 : 2)
    .attr('stroke', d => isHighlighted(d) ? '#ffd700' : 'white')
    .attr('r', d => {
      if (isHighlighted(d)) return 24
      if (d.id === selectedPerson.value) return 22
      return 16
    })
}

onMounted(() => {
  createTooltip()
})

watch(selectedPerson, () => {
  nextTick(() => {
    drawGraph()
  })
})

watch(highlightedEntities, () => {
  updateHighlights()
}, { deep: true })

watch(selectedEvent, () => {
  updateHighlights()
})
</script>

<style scoped>
.graph-container {
  position: relative;
  width: 100%;
  height: 100%;
  min-height: 400px;
  background: linear-gradient(135deg, #e0eafc 0%, #cfdef3 100%);
  border-radius: 12px;
  overflow: hidden;
  box-shadow: 0 4px 15px rgba(0, 0, 0, 0.1);
}

.graph-svg {
  width: 100%;
  height: 100%;
  min-height: 400px;
}

.graph-legend {
  position: absolute;
  top: 15px;
  right: 15px;
  background: rgba(255, 255, 255, 0.9);
  padding: 12px;
  border-radius: 8px;
  box-shadow: 0 2px 8px rgba(0, 0, 0, 0.1);
}

.legend-item {
  display: flex;
  align-items: center;
  margin-bottom: 6px;
  font-size: 12px;
  color: #333;
}

.legend-item:last-child {
  margin-bottom: 0;
}

.legend-dot {
  width: 12px;
  height: 12px;
  border-radius: 50%;
  margin-right: 8px;
}

.legend-dot.person {
  background: #4CAF50;
}

.legend-dot.location {
  background: #2196F3;
}

.legend-dot.official {
  background: #9C27B0;
}

.legend-dot.event {
  background: #FF9800;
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

:deep(.highlighted) {
  filter: drop-shadow(0 0 8px rgba(255, 215, 0, 0.8));
}
</style>
