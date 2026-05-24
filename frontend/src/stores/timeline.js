import { defineStore } from 'pinia'
import { ref } from 'vue'
import { apolloClient } from '../apollo'
import gql from 'graphql-tag'

export const useTimelineStore = defineStore('timeline', () => {
  const events = ref([])
  const selectedPerson = ref(null)
  const selectedEvent = ref(null)
  const highlightedEntities = ref([])
  const loading = ref(false)
  const error = ref(null)

  const GET_PERSON_EVENTS = gql`
    query GetPersonEvents($personName: String!) {
      personEvents(personName: $personName) {
        id
        title
        description
        eventDate
        eventType
        location
        sourceDocId
        role
        documentFilename
      }
    }
  `

  const GET_EVENT_RELATED_ENTITIES = gql`
    query GetEventRelatedEntities($eventId: String!) {
      eventRelatedEntities(eventId: $eventId) {
        id
        type
        name
        context
      }
    }
  `

  const GET_PERSONS = gql`
    query GetPersons($limit: Int!) {
      persons(limit: $limit) {
        id
        name
        documentCount
      }
    }
  `

  async function fetchPersonEvents(personName) {
    loading.value = true
    error.value = null
    try {
      const response = await apolloClient.query({
        query: GET_PERSON_EVENTS,
        variables: { personName }
      })
      events.value = response.data.personEvents || []
      selectedPerson.value = personName
      selectedEvent.value = null
      highlightedEntities.value = []
      return events.value
    } catch (e) {
      error.value = e.message
      console.error('Error fetching person events:', e)
      throw e
    } finally {
      loading.value = false
    }
  }

  async function fetchEventRelatedEntities(eventId) {
    try {
      const response = await apolloClient.query({
        query: GET_EVENT_RELATED_ENTITIES,
        variables: { eventId }
      })
      highlightedEntities.value = response.data.eventRelatedEntities || []
      return highlightedEntities.value
    } catch (e) {
      console.error('Error fetching event related entities:', e)
      return []
    }
  }

  async function fetchPersons(limit = 50) {
    try {
      const response = await apolloClient.query({
        query: GET_PERSONS,
        variables: { limit }
      })
      return response.data.persons || []
    } catch (e) {
      console.error('Error fetching persons:', e)
      return []
    }
  }

  function selectEvent(event) {
    selectedEvent.value = event
    if (event && event.id) {
      fetchEventRelatedEntities(event.id)
    } else {
      highlightedEntities.value = []
    }
  }

  function clearSelection() {
    selectedEvent.value = null
    highlightedEntities.value = []
  }

  function reset() {
    events.value = []
    selectedPerson.value = null
    selectedEvent.value = null
    highlightedEntities.value = []
    loading.value = false
    error.value = null
  }

  return {
    events,
    selectedPerson,
    selectedEvent,
    highlightedEntities,
    loading,
    error,
    fetchPersonEvents,
    fetchEventRelatedEntities,
    fetchPersons,
    selectEvent,
    clearSelection,
    reset
  }
})
