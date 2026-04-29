import request from '@/utils/request'

export function getProducts(params) {
  return request({
    url: '/products/',
    method: 'get',
    params
  })
}

export function getProductDetail(id) {
  return request({
    url: `/products/${id}/`,
    method: 'get'
  })
}

export function createProduct(data) {
  return request({
    url: '/products/',
    method: 'post',
    data
  })
}

export function updateProduct(id, data) {
  return request({
    url: `/products/${id}/`,
    method: 'put',
    data
  })
}

export function deleteProduct(id) {
  return request({
    url: `/products/${id}/`,
    method: 'delete'
  })
}

export function searchProducts(params) {
  return request({
    url: '/products/search/',
    method: 'get',
    params
  })
}

export function getCategories() {
  return request({
    url: '/products/categories/',
    method: 'get'
  })
}

export function getCategoryTree() {
  return request({
    url: '/products/categories/tree/',
    method: 'get'
  })
}

export function favoriteProduct(id) {
  return request({
    url: `/products/${id}/favorite/`,
    method: 'post'
  })
}

export function unfavoriteProduct(id) {
  return request({
    url: `/products/${id}/unfavorite/`,
    method: 'post'
  })
}
