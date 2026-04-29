import request from '@/utils/request'

export function createPayment(data) {
  return request({
    url: '/payments/create_payment/',
    method: 'post',
    data
  })
}

export function getPayments(params) {
  return request({
    url: '/payments/',
    method: 'get',
    params
  })
}

export function recharge(data) {
  return request({
    url: '/payments/recharge/',
    method: 'post',
    data
  })
}

export function getBalance() {
  return request({
    url: '/payments/balance/',
    method: 'get'
  })
}
