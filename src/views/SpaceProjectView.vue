<template>
  <article class="pv wrap sv">
    <nav class="sv-top" aria-label="Điều hướng">
      <router-link class="pv-nav-link glow-hover" to="/khong-gian"><span aria-hidden="true">←</span> Không gian</router-link>
      <router-link v-if="project" class="pv-nav-link glow-hover" :to="'/du-an/' + slug">
        Xem trang dự án <span aria-hidden="true">→</span>
      </router-link>
    </nav>

    <header class="pv-head">
      <div>
        <p class="pv-eyebrow">{{ eyebrow }}</p>
        <h1 class="pv-title">{{ title }}</h1>
      </div>
      <p v-if="project?.brief" class="pv-brief">{{ project.brief }}</p>
    </header>

    <p v-if="state === 'loading'" class="pv-brief">Đang tải…</p>
    <p v-else-if="state === 'off'" class="pv-brief" role="alert">Mục không gian cần máy chủ AI, hiện chưa kết nối được.</p>
    <p v-else-if="!cards.length" class="pv-brief">Dự án này chưa có không gian nào được đăng.</p>
    <div v-else class="projects-grid">
      <SpaceTile v-for="s in cards" :key="s.id" :space="s" in-project />
    </div>
  </article>
</template>

<script setup>
/* Một dự án trong mục "Không gian": mọi ảnh đã đăng của dự án, mỗi ảnh mở trang không gian (món đồ, vật liệu,
 * bảng màu, không gian tương tự). Lưới /khong-gian gom các ảnh theo dự án và dẫn tới đây. */
import { computed, ref, watch } from 'vue'
import { useRoute } from 'vue-router'
import { toCard } from '@/api'
import { LOAI_NAME, projectBySlug } from '@/data/projects'
import { loadProjectSpaces } from '@/lib/projectSpaces'
import SpaceTile from '@/components/SpaceTile.vue'

const route = useRoute()
const slug = computed(() => String(route.params.slug))
const project = computed(() => projectBySlug(slug.value))
const cards = ref([])
const state = ref('loading') // loading | ok | off

const title = computed(() => project.value?.name || slug.value.replace(/-/g, ' '))
const eyebrow = computed(() => ['Không gian', LOAI_NAME[project.value?.loai],
  cards.value.length ? cards.value.length + ' ảnh' : ''].filter(Boolean).join(' · '))

watch(slug, async s => {
  state.value = 'loading'; cards.value = []
  const rows = await loadProjectSpaces(s)
  if (s !== slug.value) return
  if (!rows) { state.value = 'off'; return }
  cards.value = [...rows.values()]
    .sort((a, b) => a.relative_path.localeCompare(b.relative_path, 'en', { numeric: true }))
    .map(toCard)
  state.value = 'ok'
}, { immediate: true })
</script>

<style scoped>
.sv-top { display: flex; align-items: center; justify-content: space-between; gap: 16px; margin-bottom: clamp(20px, 3vw, 36px) }
</style>
