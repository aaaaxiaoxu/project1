import request from '@/utils/request'

export function register(data) {
  return request({
    url: '/users/',
    method: 'post',
    data
  })
}

export function login(data) {
  return request({
    url: '/users/login/',
    method: 'post',
    data
  })
}

export function getProfile() {
  return request({
    url: '/users/profile/',
    method: 'get'
  })
}

export function updateProfile(data) {
  return request({
    url: '/users/profile/',
    method: 'put',
    data
  })
}

export function changePassword(data) {
  return request({
    url: '/users/change_password/',
    method: 'post',
    data
  })
}

export function getMyProducts(params) {
  return request({
    url: '/users/my_products/',
    method: 'get',
    params
  })
}

export function getMyFavorites(params) {
  return request({
    url: '/users/my_favorites/',
    method: 'get',
    params
  })
}
