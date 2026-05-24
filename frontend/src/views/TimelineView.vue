<template>
  <div class="timeline-view">
    <el-container class="main-container">
      <el-header class="header">
        <div class="header-content">
          <h1 class="title">
            <el-icon><Timer /></el-icon>
            古籍人物时间线可视化
          </h1>
          <div class="search-box">
            <el-select
              v-model="selectedPersonName"
              filterable
              remote
              reserve-keyword
              placeholder="搜索并选择人物..."
              :remote-method="searchPersons"
              :loading="searching"
              style="width: 300px"
              @change="handlePersonSelect"
            >
              <el-option
                v-for="person in personOptions"
                :key="person.id"
                :label="person.name"
                :value="person.name"
              >
                <span style="float: left">{{ person.name }}</span>
                <span style="float: right; color: #8492a6; font-size: 13px">
                  {{ person.documentCount }} 篇文献
                </span>
              </el-option>
            </el-select>
          </div>
        </div>
      </el-header>

      <el-container class="content-container">
        <el-aside width="320px" class="event-panel">
          <div class="panel-header">
            <h3>
              <el-icon><List /></el-icon>
              生平事件
            </h3>
            <el-tag v-if="selectedPersonName" type="success" size="small">
              {{ selectedPersonName }}
            </el-tag>
          </div>
          
          <el-empty 
            v-if="!selectedPersonName" 
            description="请选择人物查看事件" 
            :image-size="80"
          />
          
          <el-empty 
            v-else-if="events.length === 0 && !loading" 
            description="暂无时间事件数据" 
            :image-size="80"
          >
            <template #description>
              <p>该人物暂无时间事件数据</p>
              <el-button type="primary" size="small" link @click="showAddEventDialog = true">
                添加事件
              </el-button>
            </template>
          </el-empty>

          <div v-else class="event-list">
            <div
              v-for="event in sortedEvents"
              :key="event.id"
              class="event-item"
              :class="{ active: selectedEvent?.id === event.id }"
              @click="handleEventClick(event)"
            >
              <div class="event-date">
                <el-icon><Calendar /></el-icon>
                {{ event.eventDate || '未知时间' }}
              </div>
              <div class="event-title">{{ event.title }}</div>
              <div class="event-meta">
                <el-tag v-if="event.eventType" :type="getEventTypeTag(event.eventType)" size="small">
                  {{ getEventTypeName(event.eventType) }}
                </el-tag>
                <el-tag v-if="event.location" type="info" size="small">
                  <el-icon><Location /></el-icon>
                  {{ event.location }}
                </el-tag>
              </div>
            </div>
          </div>
        </el-aside>

        <el-main class="visualization-area">
          <div class="timeline-section">
            <div class="section-header">
              <h3>
                <el-icon><TrendCharts /></el-icon>
                时间线
              </h3>
            </div>
            <D3Timeline />
          </div>

          <div class="graph-section">
            <div class="section-header">
              <h3>
                <el-icon><Share /></el-icon>
                知识图谱
              </h3>
              <div class="highlight-info" v-if="highlightedEntities.length > 0">
                <el-tag type="warning">
                  高亮 {{ highlightedEntities.length }} 个相关实体
                </el-tag>
              </div>
            </div>
            <GraphVisualization />
          </div>

          <div class="event-detail-panel" v-if="selectedEvent">
            <el-card class="event-detail-card">
              <template #header>
                <div class="card-header">
                  <span>事件详情</span>
                  <el-button type="text" @click="clearEventSelection">
                    <el-icon><Close /></el-icon>
                  </el-button>
                </div>
              </template>
              
              <h4 class="detail-title">{{ selectedEvent.title }}</h4>
              
              <el-descriptions :column="1" border size="small">
                <el-descriptions-item label="时间">
                  {{ selectedEvent.eventDate || '未知' }}
                </el-descriptions-item>
                <el-descriptions-item label="地点">
                  {{ selectedEvent.location || '未知' }}
                </el-descriptions-item>
                <el-descriptions-item label="类型">
                  {{ getEventTypeName(selectedEvent.eventType) }}
                </el-descriptions-item>
                <el-descriptions-item label="角色" v-if="selectedEvent.role">
                  {{ selectedEvent.role }}
                </el-descriptions-item>
                <el-descriptions-item label="描述" v-if="selectedEvent.description">
                  {{ selectedEvent.description }}
                </el-descriptions-item>
              </el-descriptions>

              <div class="related-entities-section" v-if="highlightedEntities.length > 0">
                <h5>相关实体</h5>
                <div class="entity-tags">
                  <el-tag
                    v-for="entity in highlightedEntities"
                    :key="entity.id"
                    :type="getEntityTagType(entity.type)"
                    style="margin: 4px"
                  >
                    {{ entity.name || entity.title }}
                  </el-tag>
                </div>
              </div>
            </el-card>
          </div>
        </el-main>
      </el-container>
    </el-container>

    <el-dialog
      v-model="showAddEventDialog"
      title="添加时间事件"
      width="500px"
    >
      <el-form :model="newEventForm" label-width="80px">
        <el-form-item label="事件标题">
          <el-input v-model="newEventForm.title" placeholder="请输入事件标题" />
        </el-form-item>
        <el-form-item label="时间">
          <el-input v-model="newEventForm.eventDate" placeholder="如：1234年 或 -221年（公元前）" />
        </el-form-item>
        <el-form-item label="类型">
          <el-select v-model="newEventForm.eventType" placeholder="请选择事件类型">
            <el-option label="生平事件" value="life_event" />
            <el-option label="任命" value="appointment" />
            <el-option label="战争" value="battle" />
            <el-option label="著作" value="publication" />
            <el-option label="会面" value="meeting" />
            <el-option label="逝世" value="death" />
          </el-select>
        </el-form-item>
        <el-form-item label="地点">
          <el-input v-model="newEventForm.location" placeholder="请输入地点" />
        </el-form-item>
        <el-form-item label="描述">
          <el-input
            v-model="newEventForm.description"
            type="textarea"
            :rows="3"
            placeholder="请输入事件描述"
          />
        </el-form-item>
      </el-form>
      <template #footer>
        <el-button @click="showAddEventDialog = false">取消</el-button>
        <el-button type="primary" @click="handleAddEvent">添加</el-button>
      </template>
    </el-dialog>
  </div>
</template>

<script setup>
import { ref, computed, onMounted } from 'vue'
import { useTimelineStore } from '../stores/timeline'
import { storeToRefs } from 'pinia'
import D3Timeline from '../components/D3Timeline.vue'
import GraphVisualization from '../components/GraphVisualization.vue'
import {
  Timer,
  List,
  Calendar,
  Location,
  TrendCharts,
  Share,
  Close
} from '@element-plus/icons-vue'
import { ElMessage } from 'element-plus'
import { apolloClient } from '../apollo'
import gql from 'graphql-tag'

const timelineStore = useTimelineStore()
const { 
  events, 
  selectedEvent, 
  highlightedEntities, 
  loading, 
  selectedPerson 
} = storeToRefs(timelineStore)

const { 
  fetchPersonEvents, 
  fetchPersons, 
  selectEvent, 
  clearSelection 
} = timelineStore

const selectedPersonName = ref('')
const personOptions = ref([])
const searching = ref(false)
const showAddEventDialog = ref(false)

const newEventForm = ref({
  title: '',
  eventDate: '',
  eventType: 'life_event',
  location: '',
  description: ''
})

const sortedEvents = computed(() => {
  return [...events.value].sort((a, b) => {
    if (!a.eventDate) return 1
    if (!b.eventDate) return -1
    return a.eventDate.localeCompare(b.eventDate)
  })
})

async function searchPersons(query) {
  if (!query) {
    personOptions.value = []
    return
  }
  
  searching.value = true
  try {
    const persons = await fetchPersons(50)
    personOptions.value = persons.filter(p => 
      p.name.toLowerCase().includes(query.toLowerCase())
    )
  } catch (e) {
    console.error('Search error:', e)
  } finally {
    searching.value = false
  }
}

function handlePersonSelect(personName) {
  if (personName) {
    fetchPersonEvents(personName)
  }
}

function handleEventClick(event) {
  selectEvent(event)
}

function clearEventSelection() {
  clearSelection()
}

function getEventTypeTag(eventType) {
  const typeMap = {
    'life_event': 'success',
    'appointment': 'primary',
    'battle': 'danger',
    'publication': 'warning',
    'meeting': 'info',
    'death': 'info'
  }
  return typeMap[eventType] || 'info'
}

function getEventTypeName(eventType) {
  const typeMap = {
    'life_event': '生平事件',
    'appointment': '任命',
    'battle': '战争',
    'publication': '著作',
    'meeting': '会面',
    'death': '逝世'
  }
  return typeMap[eventType] || '其他'
}

function getEntityTagType(entityType) {
  const typeMap = {
    'PERSON': 'success',
    'LOCATION': 'primary',
    'OFFICIAL_TITLE': 'warning',
    'EVENT': 'danger'
  }
  return typeMap[entityType] || 'info'
}

async function handleAddEvent() {
  if (!newEventForm.value.title) {
    ElMessage.warning('请输入事件标题')
    return
  }

  try {
    const CREATE_EVENT = gql`
      mutation CreateEvent(
        $title: String!,
        $description: String,
        $eventDate: String,
        $eventType: String,
        $location: String
      ) {
        createEvent(
          title: $title,
          description: $description,
          eventDate: $eventDate,
          eventType: $eventType,
          location: $location
        ) {
          id
          title
        }
      }
    `

    const response = await apolloClient.mutate({
      mutation: CREATE_EVENT,
      variables: {
        title: newEventForm.value.title,
        description: newEventForm.value.description,
        eventDate: newEventForm.value.eventDate,
        eventType: newEventForm.value.eventType,
        location: newEventForm.value.location
      }
    })

    const eventId = response.data.createEvent.id

    if (selectedPerson.value) {
      const LINK_EVENT = gql`
        mutation LinkPersonToEvent($personName: String!, $eventId: String!) {
          linkPersonToEvent(personName: $personName, eventId: $eventId, role: "participant")
        }
      `

      await apolloClient.mutate({
        mutation: LINK_EVENT,
        variables: {
          personName: selectedPerson.value,
          eventId: eventId
        }
      })

      await fetchPersonEvents(selectedPerson.value)
    }

    ElMessage.success('事件添加成功')
    showAddEventDialog.value = false
    
    newEventForm.value = {
      title: '',
      eventDate: '',
      eventType: 'life_event',
      location: '',
      description: ''
    }
  } catch (e) {
    console.error('Error adding event:', e)
    ElMessage.error('添加事件失败')
  }
}

onMounted(async () => {
  const persons = await fetchPersons(10)
  personOptions.value = persons
})
</script>

<style scoped>
.timeline-view {
  width: 100%;
  height: 100vh;
  overflow: hidden;
}

.main-container {
  height: 100%;
}

.header {
  background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
  color: white;
  padding: 0;
  height: 70px;
  display: flex;
  align-items: center;
}

.header-content {
  width: 100%;
  display: flex;
  align-items: center;
  justify-content: space-between;
  padding: 0 24px;
}

.title {
  display: flex;
  align-items: center;
  gap: 10px;
  margin: 0;
  font-size: 22px;
  font-weight: 600;
}

.content-container {
  height: calc(100vh - 70px);
  background: #f5f7fa;
}

.event-panel {
  background: white;
  border-right: 1px solid #e4e7ed;
  display: flex;
  flex-direction: column;
  height: 100%;
}

.panel-header {
  padding: 16px;
  border-bottom: 1px solid #e4e7ed;
  display: flex;
  align-items: center;
  justify-content: space-between;
}

.panel-header h3 {
  margin: 0;
  font-size: 16px;
  display: flex;
  align-items: center;
  gap: 8px;
}

.event-list {
  flex: 1;
  overflow-y: auto;
  padding: 12px;
}

.event-item {
  padding: 12px;
  border-radius: 8px;
  margin-bottom: 8px;
  cursor: pointer;
  transition: all 0.2s;
  border: 2px solid transparent;
  background: #f8f9fa;
}

.event-item:hover {
  background: #e9ecef;
  transform: translateX(4px);
}

.event-item.active {
  border-color: #667eea;
  background: linear-gradient(135deg, rgba(102, 126, 234, 0.1) 0%, rgba(118, 75, 162, 0.1) 100%);
}

.event-date {
  font-size: 12px;
  color: #667eea;
  display: flex;
  align-items: center;
  gap: 4px;
  margin-bottom: 4px;
}

.event-title {
  font-size: 14px;
  font-weight: 500;
  color: #333;
  margin-bottom: 8px;
}

.event-meta {
  display: flex;
  gap: 6px;
  flex-wrap: wrap;
}

.visualization-area {
  display: flex;
  flex-direction: column;
  gap: 16px;
  padding: 16px;
  height: 100%;
  overflow-y: auto;
}

.timeline-section,
.graph-section {
  background: white;
  border-radius: 12px;
  padding: 16px;
  box-shadow: 0 2px 12px rgba(0, 0, 0, 0.05);
}

.timeline-section {
  flex-shrink: 0;
}

.graph-section {
  flex: 1;
  min-height: 400px;
  position: relative;
}

.section-header {
  display: flex;
  align-items: center;
  justify-content: space-between;
  margin-bottom: 16px;
}

.section-header h3 {
  margin: 0;
  font-size: 16px;
  display: flex;
  align-items: center;
  gap: 8px;
  color: #333;
}

.highlight-info {
  display: flex;
  align-items: center;
  gap: 8px;
}

.event-detail-panel {
  position: fixed;
  right: 16px;
  bottom: 16px;
  width: 350px;
  z-index: 100;
}

.event-detail-card {
  box-shadow: 0 8px 32px rgba(0, 0, 0, 0.15);
}

.card-header {
  display: flex;
  justify-content: space-between;
  align-items: center;
  font-weight: 600;
}

.detail-title {
  margin: 0 0 12px 0;
  font-size: 18px;
  color: #333;
}

.related-entities-section {
  margin-top: 16px;
  padding-top: 16px;
  border-top: 1px solid #e4e7ed;
}

.related-entities-section h5 {
  margin: 0 0 8px 0;
  font-size: 14px;
  color: #666;
}

.entity-tags {
  display: flex;
  flex-wrap: wrap;
}
</style>
