import { ref, onMounted, onUnmounted } from 'vue'

const baseWidth = 1920
const baseHeight = 1080

export function useDraw() {
  const appRef = ref<HTMLElement | null>(null)
  let drawTiming: ReturnType<typeof setTimeout> | null = null

  const calcRate = () => {
    if (!appRef.value) return
    
    const windowWidth = window.innerWidth
    const windowHeight = window.innerHeight
    
    const scaleX = windowWidth / baseWidth
    const scaleY = windowHeight / baseHeight
    const scale = Math.min(scaleX, scaleY)
    
    appRef.value.style.transform = `translate(-50%, -50%) scale(${scale})`
  }

  const resize = () => {
    if (drawTiming) clearTimeout(drawTiming)
    drawTiming = setTimeout(() => {
      calcRate()
    }, 200)
  }

  onMounted(() => {
    calcRate()
    window.addEventListener('resize', resize)
  })

  onUnmounted(() => {
    window.removeEventListener('resize', resize)
  })

  return { appRef }
}
