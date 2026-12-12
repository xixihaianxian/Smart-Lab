import { ref } from 'vue'

export const username = ref(localStorage.getItem('token') ? localStorage.getItem('username') || '' : '')
export const avatar = ref(localStorage.getItem('token') ? localStorage.getItem('avatar') || null : null)
export const email = ref(localStorage.getItem('token') ? localStorage.getItem('email') || '' : '')
export const phone = ref(localStorage.getItem('token') ? localStorage.getItem('phone') || '' : '')

export function updateProfile(data) {
  username.value = data.userName ?? data.username ?? ''
  email.value = data.email ?? ''
  phone.value = data.phone ?? ''
  avatar.value = data.avatar || null
  localStorage.setItem('username', username.value)
  localStorage.setItem('email', email.value)
  localStorage.setItem('phone', phone.value)
  if (avatar.value) localStorage.setItem('avatar', avatar.value)
  else localStorage.removeItem('avatar')
}

export function clearLogin() {
  for (const key of ['token', 'username', 'email', 'phone', 'avatar']) {
    localStorage.removeItem(key)
  }
  username.value = ''
  email.value = ''
  phone.value = ''
  avatar.value = null
}

export function saveLogin(token, name, avatarUrl, userEmail, userPhone) {
  localStorage.setItem('token', token)
  updateProfile({ userName: name, avatar: avatarUrl, email: userEmail, phone: userPhone })
}
