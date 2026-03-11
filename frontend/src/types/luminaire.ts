export interface LuminaireProduct {
  产品ID: number
  产品型号: string
  产品编号: string
  品牌: string
  源文件路径: string
  文件夹名称: string
  JSON文件: string
}

export interface LuminaireData {
  导出时间: string
  产品总数: number
  产品列表: LuminaireProduct[]
}

export interface LuminaireFilter {
  keyword: string
  brand: string
  productId: string
}

export interface BrandOption {
  label: string
  value: string
  count: number
}
