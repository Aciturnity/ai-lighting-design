import request from '@/utils/request'

/**
 * 素材信息响应模式
 */
interface MaterialInfo {
    id: number
    original_filename: string
    file_path: string
    thumbnail_path?: string
    file_size: number
    file_type: string
    width?: number
    height?: number
    tags?: string[]
    is_ai_generated: boolean
    source_material_id?: number
    ai_prompt?: string
    created_at: string
}


interface MaterialList {
    /**
   * 素材列表响应模式
   */
    items: MaterialInfo[];
    total: number;
    page: number;
    size: number;
    pages: number;
}


export function getMaterialByCategoryId(
    categoryId?: number | null, 
    options?: {
        page?: number;
        size?: number;
    },
    recursive?: boolean | false
) {
    return request.get<MaterialList>(`/materials`, 
    {
        params: {
            category_id: categoryId,
            page: options?.page ?? 1,
            size: options?.size ?? 10,
            recursive:recursive
        }
    })
}


export function deleteMaterialByID(material_id ?:number|null) {
    return request.delete(`/materials/${material_id}`)
}



