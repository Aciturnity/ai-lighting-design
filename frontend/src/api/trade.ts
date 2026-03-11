import request from '@/utils/request'

export interface PurchaseOrder {
  id: string
  user_id: number
  supplier: string
  product: string
  quantity: number
  amount: number
  status: string
  create_time: string
}

export interface PurchaseOrderCreate {
  supplier: string
  product: string
  quantity: number
  amount: number
}

export interface InventoryItem {
  id: number
  sku: string
  name: string
  brand: string
  stock: number
  price: number
  location: string
}

export interface SalesOrder {
  id: string
  user_id: number
  customer: string
  product: string
  quantity: number
  amount: number
  status: string
  create_time: string
}

export interface SalesOrderCreate {
  customer: string
  product: string
  quantity: number
  amount: number
}

export interface TradeStatistics {
  total_purchase_amount: number
  total_sales_amount: number
  total_inventory: number
  low_stock_count: number
}

export function getTradeStatistics() {
  return request.get<TradeStatistics>('/trade/statistics')
}

export function getPurchaseOrders(status?: string) {
  return request.get<PurchaseOrder[]>('/trade/purchase', { params: { status } })
}

export function createPurchaseOrder(data: PurchaseOrderCreate) {
  return request.post<PurchaseOrder>('/trade/purchase', data)
}

export function completePurchaseOrder(orderId: string) {
  return request.post<PurchaseOrder>(`/trade/purchase/${orderId}/complete`)
}

export function getInventory(params?: { keyword?: string; low_stock?: boolean }) {
  return request.get<InventoryItem[]>('/trade/inventory', { params })
}

export function updateInventory(itemId: number, stock: number) {
  return request.put<InventoryItem>(`/trade/inventory/${itemId}`, { stock })
}

export function getSalesOrders(status?: string) {
  return request.get<SalesOrder[]>('/trade/sales', { params: { status } })
}

export function createSalesOrder(data: SalesOrderCreate) {
  return request.post<SalesOrder>('/trade/sales', data)
}

export function completeSalesOrder(orderId: string) {
  return request.post<SalesOrder>(`/trade/sales/${orderId}/complete`)
}
