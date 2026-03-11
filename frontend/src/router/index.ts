import { createRouter, createWebHistory } from 'vue-router'
import { useAuthStore } from '@/stores/auth'

const router = createRouter({
  history: createWebHistory(import.meta.env.BASE_URL),
  routes: [
    {
      path: '/login',
      name: 'Login',
      component: () => import('@/views/auth/LoginView.vue'),
      meta: {
        title: '登录',
        requiresAuth: false,
        layout: 'auth'
      }
    },
    {
      path: '/register',
      name: 'Register',
      component: () => import('@/views/auth/RegisterView.vue'),
      meta: {
        title: '注册',
        requiresAuth: false,
        layout: 'auth'
      }
    },
    {
      path: '/lighting/dashboard',
      name: 'LightingDashboard',
      component: () => import('@/views/lighting/DashboardView.vue'),
      meta: {
        title: '数据大屏',
        requiresAuth: true,
        layout: 'fullscreen'
      }
    },
    {
      path: '/',
      component: () => import('@/layouts/MainLayout.vue'),
      meta: {
        requiresAuth: true
      },
      children: [
        {
          path: '',
          redirect: '/lighting/luminaires'
        },
        {
          path: '/lighting/luminaires',
          name: 'Luminaires',
          component: () => import('@/views/luminaires/LuminairesView.vue'),
          meta: {
            title: '灯具库',
            requiresAuth: true
          }
        },
        {
          path: '/lighting/data',
          name: 'LightingData',
          component: () => import('@/views/lighting/DataCollectView.vue'),
          meta: {
            title: '数据采集与处理',
            requiresAuth: true
          }
        },
        {
          path: '/lighting/audit',
          name: 'LightingAudit',
          component: () => import('@/views/lighting/AuditView.vue'),
          meta: {
            title: '灯具方案审核',
            requiresAuth: true
          }
        },

        {
          path: '/lighting/design',
          name: 'InteriorDesign',
          component: () => import('@/views/lighting/InteriorDesignView.vue'),
          meta: {
            title: '室内设计生成',
            requiresAuth: true
          }
        },
        {
          path: '/lighting/design-proposal',
          name: 'DesignProposal',
          component: () => import('@/views/lighting/DesignProposalView.vue'),
          meta: {
            title: '设计方案生成',
            requiresAuth: true
          }
        },
        {
          path: '/profile',
          name: 'Profile',
          component: () => import('@/views/profile/ProfileView.vue'),
          meta: {
            title: '个人中心',
            requiresAuth: true
          }
        }
      ]
    },
    {
      path: '/:pathMatch(.*)*',
      name: 'NotFound',
      component: () => import('@/views/error/NotFoundView.vue'),
      meta: {
        title: '页面未找到'
      }
    }
  ]
})

// 路由守卫
router.beforeEach((to, from, next) => {
  // 设置页面标题
  if (to.meta.title) {
    document.title = `${to.meta.title} - 智能灯光设计平台`
  }

  // 临时禁用认证检查，允许直接访问所有页面
  // const authStore = useAuthStore()
  // if (to.meta.requiresAuth && !authStore.isAuthenticated) {
  //   next('/login')
  //   return
  // }

  // 如果已登录用户访问登录/注册页面，重定向到首页
  const authStore = useAuthStore()
  if (authStore.isAuthenticated && (to.name === 'Login' || to.name === 'Register')) {
    next('/lighting/luminaires')
    return
  }

  next()
})

export default router
