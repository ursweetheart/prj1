<template>
  <!-- Một dự án trong mục "Không gian": ảnh đại diện + số ảnh, mở trang các không gian của dự án -->
  <router-link class="project space-tile group-tile" :to="'/khong-gian/du-an/' + group.slug">
    <div class="project-img">
      <img :srcset="group.cover.srcset || null" sizes="(max-width: 640px) 50vw, (max-width: 1100px) 33vw, 25vw"
           :src="group.cover.img" :alt="group.name" loading="lazy" decoding="async">
      <span class="group-count num">{{ group.spaces.length }} ảnh</span>
    </div>
    <h3 class="project-name">{{ group.name }}</h3>
    <p class="project-meta">{{ meta }}</p>
  </router-link>
</template>

<script setup>
import { computed } from 'vue'
import { PC_LABEL } from '@/data'
import { LOAI_NAME } from '@/data/projects'

const props = defineProps({ group: Object }) // { slug, name, loai, cover: card, spaces: [card] }

// loại dự án · các phong cách AI đọc được trong các ảnh
const meta = computed(() => {
  const styles = [...new Set(props.group.spaces.map(s => PC_LABEL[s.phongcach]).filter(Boolean))].slice(0, 2)
  return [LOAI_NAME[props.group.loai], ...styles].filter(Boolean).join(' · ')
})
</script>

<style scoped>
.project-img { position: relative }
.group-count { position: absolute; right: 12px; bottom: 12px; padding: 4px 10px; border-radius: 999px;
               background: rgba(0, 0, 0, .55); color: #fff; font-size: 12px; letter-spacing: 0.04em;
               backdrop-filter: blur(6px) }
</style>
