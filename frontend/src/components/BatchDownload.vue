<template>
  <div class="batch-download">
    <div class="input-section">
      <el-input
        v-model="batchUrls"
        type="textarea"
        :rows="6"
        placeholder="请输入多个视频链接，每行一个，或用逗号分隔&#10;示例：&#10;https://v.douyin.com/xxxx/&#10;https://www.bilibili.com/video/xxxx"
      />
      <div class="actions">
        <el-button @click="clearUrls">
          <el-icon class="mr-1"><Delete /></el-icon>
          清空
        </el-button>
        <el-button type="primary" :loading="parsing" @click="handleParseBatch">
          <el-icon class="mr-1"><Search /></el-icon>
          解析全部
        </el-button>
      </div>
    </div>

    <div v-if="errorMessage" class="error-section">
      <el-alert :title="errorMessage" type="error" show-icon :closable="false" />
    </div>

    <div v-if="videoList.length > 0" class="video-list-section">
      <div class="list-header">
        <h3>已解析视频 ({{ videoList.length }})</h3>
        <div class="header-actions">
          <el-checkbox v-model="selectAll" :indeterminate="isIndeterminate" @change="handleSelectAll">
            全选
          </el-checkbox>
          <el-select v-model="defaultQuality" placeholder="默认清晰度" size="small" style="width: 140px">
            <el-option label="最佳质量" value="best" />
            <el-option label="最高画质" value="highest" />
            <el-option label="中等质量" value="medium" />
          </el-select>
          <el-select v-model="downloadType" placeholder="下载类型" size="small" style="width: 120px">
            <el-option label="视频" value="video" />
            <el-option label="音频" value="audio" />
          </el-select>
        </div>
      </div>

      <div class="video-list">
        <el-card
          v-for="(item, index) in videoList"
          :key="index"
          class="video-item"
          :class="{ selected: item.selected }"
        >
          <div class="video-row">
            <el-checkbox v-model="item.selected" />
            <div class="video-thumb">
              <el-image :src="item.info.thumbnail" fit="cover" class="thumb-img">
                <template #error>
                  <div class="thumb-placeholder">
                    <el-icon><VideoPlay /></el-icon>
                  </div>
                </template>
              </el-image>
            </div>
            <div class="video-info">
              <div class="info-row">
                <el-tag size="small" :type="getPlatformTagType(item.info.platform)">
                  {{ getPlatformName(item.info.platform) }}
                </el-tag>
                <span class="duration">{{ item.info.duration_str }}</span>
              </div>
              <h4 class="title">{{ item.info.title }}</h4>
              <div class="info-row">
                <el-select v-model="item.format_id" placeholder="选择格式" size="small" style="width: 180px">
                  <el-option
                    v-for="fmt in item.info.video_formats"
                    :key="fmt.format_id"
                    :label="`${fmt.resolution || '自动'} - ${fmt.format_note}`"
                    :value="fmt.format_id"
                  />
                </el-select>
                <el-switch
                  v-model="item.audio_only"
                  active-text="音频"
                  inactive-text="视频"
                  size="small"
                />
              </div>
            </div>
            <el-button
              type="danger"
              link
              @click="removeItem(index)"
            >
              <el-icon><Close /></el-icon>
            </el-button>
          </div>
        </el-card>
      </div>

      <div class="download-section">
        <el-button
          type="primary"
          size="large"
          :loading="downloading"
          :disabled="selectedCount === 0"
          @click="handleBatchDownload"
        >
          <el-icon class="mr-1"><Download /></el-icon>
          批量下载 ({{ selectedCount }})
        </el-button>
      </div>
    </div>

    <div v-if="downloadResults.length > 0" class="results-section">
      <el-card>
        <template #header>
          <div class="results-header">
            <span>下载结果</span>
            <el-button link @click="downloadResults = []">清空</el-button>
          </div>
        </template>
        <div class="results-list">
          <div v-for="(result, index) in downloadResults" :key="index" class="result-item">
            <el-icon
              :class="result.success ? 'success-icon' : 'error-icon'"
            >
              <component :is="result.success ? 'SuccessFilled' : 'CircleCloseFilled'" />
            </el-icon>
            <span class="result-title">{{ result.title }}</span>
            <el-button
              v-if="result.success && result.url"
              link
              type="primary"
              @click="downloadFile(result.url)"
            >
              下载
            </el-button>
            <span v-else class="error-text">{{ result.error }}</span>
          </div>
        </div>
      </el-card>
    </div>
  </div>
</template>

<script setup>
import { ref, computed } from 'vue'
import { ElMessage } from 'element-plus'
import { videoApi } from '../api'

const batchUrls = ref('')
const parsing = ref(false)
const downloading = ref(false)
const videoList = ref([])
const errorMessage = ref('')
const selectAll = ref(false)
const defaultQuality = ref('best')
const downloadType = ref('video')
const downloadResults = ref([])

const platformNames = {
  douyin: '抖音',
  bilibili: 'B站',
  youtube: 'YouTube',
  xigua: '西瓜视频',
  weibo: '微博',
  kuaishou: '快手',
  xiaohongshu: '小红书',
  zhihu: '知乎',
  instagram: 'Instagram',
  twitter: 'Twitter/X',
  facebook: 'Facebook',
  unknown: '未知平台',
}

const getPlatformName = (platform) => platformNames[platform] || '未知平台'

const getPlatformTagType = (platform) => {
  const types = {
    douyin: 'danger',
    bilibili: 'primary',
    youtube: 'success',
    xigua: 'warning',
    weibo: 'danger',
    kuaishou: 'warning',
    xiaohongshu: 'danger',
    zhihu: 'info',
    instagram: 'danger',
    twitter: 'info',
    facebook: 'primary',
    unknown: '',
  }
  return types[platform] || ''
}

const selectedCount = computed(() => videoList.value.filter((v) => v.selected).length)

const isIndeterminate = computed(() => {
  const count = selectedCount.value
  return count > 0 && count < videoList.value.length
})

const clearUrls = () => {
  batchUrls.value = ''
  videoList.value = []
  downloadResults.value = []
  errorMessage.value = ''
}

const parseUrls = () => {
  const urls = batchUrls.value
    .split(/[\n,，]/)
    .map((u) => u.trim())
    .filter((u) => u.length > 0)
  return [...new Set(urls)]
}

const handleParseBatch = async () => {
  const urls = parseUrls()
  if (urls.length === 0) {
    ElMessage.warning('请输入视频链接')
    return
  }

  parsing.value = true
  errorMessage.value = ''
  videoList.value = []

  const results = []
  const errors = []

  for (const url of urls) {
    try {
      const res = await videoApi.parse(url)
      if (res.data.success) {
        const info = res.data.data
        results.push({
          url,
          info,
          selected: true,
          format_id: info.video_formats[0]?.format_id || '',
          audio_only: downloadType.value === 'audio',
        })
      }
    } catch (error) {
      errors.push(`${url}: ${error.response?.data?.detail || '解析失败'}`)
    }
  }

  videoList.value = results

  if (errors.length > 0) {
    errorMessage.value = `部分视频解析失败：${errors.length}/${urls.length}`
  }

  if (results.length > 0) {
    ElMessage.success(`成功解析 ${results.length} 个视频`)
  }

  parsing.value = false
}

const handleSelectAll = (val) => {
  videoList.value.forEach((item) => {
    item.selected = val
  })
}

const removeItem = (index) => {
  videoList.value.splice(index, 1)
}

const handleBatchDownload = async () => {
  const selected = videoList.value.filter((v) => v.selected)
  if (selected.length === 0) {
    ElMessage.warning('请选择要下载的视频')
    return
  }

  downloading.value = true
  downloadResults.value = []

  const items = selected.map((item) => ({
    url: item.url,
    title: item.info.title,
    format_id: item.format_id,
    audio_only: item.audio_only,
  }))

  try {
    const res = await videoApi.batchDownload(items)
    if (res.data.success) {
      downloadResults.value = res.data.data.map((task) => ({
        title: task.title,
        success: task.status === 'completed',
        url: task.download_url,
        error: task.error,
      }))
      ElMessage.success('批量下载完成')
    }
  } catch (error) {
    ElMessage.error('批量下载失败')
  } finally {
    downloading.value = false
  }
}

const downloadFile = (url) => {
  const link = document.createElement('a')
  link.href = url
  link.download = ''
  document.body.appendChild(link)
  link.click()
  document.body.removeChild(link)
}
</script>

<style scoped>
.batch-download {
  padding: 10px 0;
}

.input-section {
  margin-bottom: 20px;
}

.actions {
  display: flex;
  justify-content: flex-end;
  gap: 10px;
  margin-top: 10px;
}

.error-section {
  margin-bottom: 20px;
}

.video-list-section {
  margin-bottom: 20px;
}

.list-header {
  display: flex;
  justify-content: space-between;
  align-items: center;
  margin-bottom: 15px;
}

.list-header h3 {
  margin: 0;
  font-size: 16px;
}

.header-actions {
  display: flex;
  gap: 10px;
  align-items: center;
}

.video-list {
  display: flex;
  flex-direction: column;
  gap: 10px;
}

.video-item {
  transition: all 0.2s;
}

.video-item.selected {
  border-color: #667eea;
}

.video-row {
  display: flex;
  align-items: center;
  gap: 15px;
}

.video-thumb {
  width: 100px;
  height: 70px;
  flex-shrink: 0;
  border-radius: 4px;
  overflow: hidden;
  background: #f5f5f5;
}

.thumb-img {
  width: 100%;
  height: 100%;
}

.thumb-placeholder {
  width: 100%;
  height: 100%;
  display: flex;
  align-items: center;
  justify-content: center;
  color: #999;
  font-size: 24px;
}

.video-info {
  flex: 1;
  min-width: 0;
}

.info-row {
  display: flex;
  align-items: center;
  gap: 10px;
  margin-bottom: 4px;
}

.title {
  font-size: 14px;
  margin: 4px 0;
  display: -webkit-box;
  -webkit-line-clamp: 1;
  -webkit-box-orient: vertical;
  overflow: hidden;
}

.duration {
  font-size: 12px;
  color: #909399;
}

.download-section {
  display: flex;
  justify-content: center;
  margin-top: 20px;
}

.results-section {
  margin-top: 20px;
}

.results-header {
  display: flex;
  justify-content: space-between;
  align-items: center;
}

.results-list {
  display: flex;
  flex-direction: column;
  gap: 10px;
}

.result-item {
  display: flex;
  align-items: center;
  gap: 10px;
  padding: 8px;
  background: #f5f7fa;
  border-radius: 4px;
}

.success-icon {
  color: #67c23a;
}

.error-icon {
  color: #f56c6c;
}

.result-title {
  flex: 1;
  font-size: 14px;
}

.error-text {
  font-size: 12px;
  color: #f56c6c;
}
</style>
