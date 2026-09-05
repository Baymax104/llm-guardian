import type { ApiEnvelope, MenuItem } from '@/types/api'

/**
 * 菜单注入：在真实登录菜单响应上追加「模型代理」「安全规则」两个分组。
 *
 * 后端菜单 seed 尚未包含安全模块导航（后端实现延后），前端在 mock 阶段
 * 于 getUserMenu 响应层注入；后端就绪后移除注入即可。
 */

type InjectedMenuNode = MenuItem & {
  name?: string
  order?: number
  is_hidden?: boolean
  redirect?: string | null
}

const buildNode = (
  node: Partial<InjectedMenuNode> & { id: number; name: string; path: string; icon: string },
): InjectedMenuNode => ({
  title: node.name,
  children: [],
  is_hidden: false,
  order: 0,
  redirect: null,
  ...node,
})

const buildProxyGroup = (): InjectedMenuNode =>
  buildNode({
    id: -100,
    name: '模型代理',
    path: '/proxy',
    icon: 'lucide:waypoints',
    redirect: '/proxies',
    children: [
      buildNode({ id: -101, name: '代理管理', path: '/proxies', icon: 'lucide:arrow-left-right' }),
      buildNode({ id: -102, name: 'API Key', path: '/api-keys', icon: 'lucide:key-round' }),
    ],
  })

const buildSafetyGroup = (): InjectedMenuNode =>
  buildNode({
    id: -200,
    name: '安全规则',
    path: '/safety',
    icon: 'lucide:shield-check',
    redirect: '/safety/rules',
    children: [
      buildNode({ id: -201, name: '规则管理', path: '/safety/rules', icon: 'lucide:scroll-text' }),
      buildNode({ id: -202, name: '安全模型', path: '/safety/models', icon: 'lucide:bot' }),
    ],
  })

const insertBefore = (items: InjectedMenuNode[], targetPath: string, node: InjectedMenuNode): InjectedMenuNode[] => {
  const index = items.findIndex((item) => item.path === targetPath)
  if (index === -1) {
    items.push(node)
    return items
  }
  items.splice(index, 0, node)
  return items
}

const reindexOrder = (items: InjectedMenuNode[]): InjectedMenuNode[] => {
  items.forEach((item, index) => {
    item.order = (index + 1) * 10
  })
  return items
}

export const injectSafetyMenu = (envelope: ApiEnvelope<MenuItem[]>): ApiEnvelope<MenuItem[]> => {
  if (envelope.code !== 200 || !Array.isArray(envelope.data)) {
    return envelope
  }

  const menus = JSON.parse(JSON.stringify(envelope.data)) as InjectedMenuNode[]
  const hasModule = menus.some((item) => item.path === '/proxy' || item.path === '/safety')
  if (hasModule) {
    return envelope
  }

  insertBefore(menus, '/system', buildProxyGroup())
  insertBefore(menus, '/system', buildSafetyGroup())
  reindexOrder(menus)

  return { ...envelope, data: menus as MenuItem[] }
}
