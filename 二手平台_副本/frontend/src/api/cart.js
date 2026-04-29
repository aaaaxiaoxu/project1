import request from '@/utils/request'

export function getCart() {
  return request({
    url: '/cart/',
    method: 'get'
  })
}

export function addToCart(data) {
  return request({
    url: '/cart/',
    method: 'post',
    data
  })
}

export function updateCartItem(id, data) {
  return request({
    url: `/cart/${id}/`,
    method: 'put',
    data
  })
}

export function deleteCartItem(id) {
  return request({
    url: `/cart/${id}/`,
    method: 'delete'
  })
}

export function selectAllCart() {
  return request({
    url: '/cart/select_all/',
    method: 'post'
  })
}

export function unselectAllCart() {
  return request({
    url: '/cart/unselect_all/',
    method: 'post'
  })
}

export function clearCart() {
  return request({
    url: '/cart/clear/',
    method: 'post'
  })
}

export function batchDeleteCart(data) {
  return request({
    url: '/cart/batch_delete/',
    method: 'post',
    data
  })
}
