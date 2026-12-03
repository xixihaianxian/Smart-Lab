import { ref } from 'vue'

export const username = ref(localStorage.getItem('token') ? localStorage.getItem('username') || '' : '')

export function saveLogin(token, name) {
  localStorage.setItem('token', token)
  localStorage.setItem('username', name)
  username.value = name
}
