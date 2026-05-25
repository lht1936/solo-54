<template>
  <div class="app-container">
    <header class="app-header">
      <el-icon class="logo-icon"><VideoPlay /></el-icon>
      <h1>视频去水印下载器</h1>
      <span class="subtitle">支持抖音、B站、YouTube 等多平台</span>
    </header>

    <main class="app-main">
      <el-tabs v-model="activeTab" class="main-tabs">
        <el-tab-pane label="单个下载" name="single">
          <SingleDownload />
        </el-tab-pane>
        <el-tab-pane label="批量下载" name="batch">
          <BatchDownload />
        </el-tab-pane>
      </el-tabs>
    </main>

    <footer class="app-footer">
      <p>支持平台：抖音 | B站 | YouTube | 西瓜 | 微博 | 快手 | 小红书 | 知乎 | Instagram | Twitter | Facebook</p>
    </footer>
  </div>
</template>

<script setup>
import { ref } from 'vue'
import SingleDownload from './components/SingleDownload.vue'
import BatchDownload from './components/BatchDownload.vue'

const activeTab = ref('single')
</script>

<style scoped>
.app-container {
  min-height: 100vh;
  display: flex;
  flex-direction: column;
  background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
}

.app-header {
  padding: 40px 20px;
  text-align: center;
  color: white;
}

.logo-icon {
  font-size: 48px;
  margin-bottom: 10px;
}

.app-header h1 {
  font-size: 32px;
  margin: 10px 0;
  font-weight: 600;
}

.subtitle {
  font-size: 14px;
  opacity: 0.85;
}

.app-main {
  flex: 1;
  padding: 20px;
  display: flex;
  justify-content: center;
}

.main-tabs {
  width: 100%;
  max-width: 900px;
  background: white;
  border-radius: 16px;
  padding: 20px;
  box-shadow: 0 10px 40px rgba(0, 0, 0, 0.2);
}

.app-footer {
  padding: 20px;
  text-align: center;
  color: rgba(255, 255, 255, 0.8);
  font-size: 12px;
}

:deep(.el-tabs__item) {
  font-size: 16px;
  font-weight: 500;
}

:deep(.el-tabs__nav-wrap::after) {
  background-color: #e4e7ed;
}
</style>
