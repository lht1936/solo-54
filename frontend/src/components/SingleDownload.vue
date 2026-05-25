<template>
  <div class="single-download">
    <div class="input-section">
      <el-input
        v-model="videoUrl"
        placeholder="请输入视频链接（支持抖音、B站、YouTube 等）"
        size="large"
        clearable
        @keyup.enter="handleParse"
      >
        <template #prefix>
          <el-icon><Link /></el-icon>
        </template>
        <template #append>
          <el-button :loading="parsing" @click="handleParse">
            <el-icon class="mr-1"><Search /></el-icon>
            解析
          </el-button>
        </template>
      </el-input>
    </div>

    <div v-if="errorMessage" class="error-section">
      <el-alert :title="errorMessage" type="error" show-icon :closable="false" />
    </div>

    <div v-if="videoInfo" class="video-info-section">
      <el-card shadow="hover">
        <div class="video-card">
          <div class="video-thumbnail">
            <el-image :src="videoInfo.thumbnail" fit="cover" :preview-src-list="[videoInfo.thumbnail]">
              <template #error>
                <div class="image-placeholder">
                  <el-icon :size="48"><Picture /></el-icon>
                  <span>无缩略图</span>
                </div>
              </template>
            </el-image>
          </div>
          <div class="video-details">
            <h3 class="video-title">{{ videoInfo.title }}</h3>
            <div class="video-meta">
              <el-tag :type="getPlatformTagType(videoInfo.platform)" size="small">
                {{ getPlatformName(videoInfo.platform) }}
              </el-tag>
              <span v-if="videoInfo.uploader" class="uploader">
                <el-icon><User /></el-icon>
                {{ videoInfo.uploader }}
              </span>
              <span class="duration">
                <el-icon><Clock /></el-icon>
                {{ videoInfo.duration_str }}
              </span>
            </div>
            <p v-if="videoInfo.description" class="video-description">
              {{ videoInfo.description }}
            </p>
          </div>
        </div>
      </el-card>
    </div>

    <div v-if="videoInfo" class="download-section">
      <el-tabs v-model="downloadTab" class="download-tabs">
        <el-tab-pane label="视频下载" name="video">
          <div class="format-list">
            <div
              v-for="fmt in videoInfo.video_formats"
              :key="fmt.format_id"
              class="format-item"
              :class="{ selected: selectedFormat === fmt.format_id }"
              @click="selectedFormat = fmt.format_id"
            >
              <div class="format-info">
                <span class="resolution">{{ fmt.resolution || '自动' }}</span>
                <span v-if="fmt.fps" class="fps">{{ fmt.fps }}fps</span>
                <span class="format-note">{{ fmt.format_note }}</span>
              </div>
              <div class="format-size">
                <el-icon v-if="fmt.is_video_only"><VideoCamera /></el-icon>
                <el-icon v-else><Film /></el-icon>
                <span v-if="fmt.filesize_mb">{{ fmt.filesize_mb }} MB</span>
                <span v-else>未知大小</span>
              </div>
            </div>
          </div>
          <div class="download-actions">
            <el-button
              type="primary"
              size="large"
              :loading="downloading"
              :disabled="!selectedFormat"
              @click="handleDownload"
            >
              <el-icon class="mr-1"><Download /></el-icon>
              下载视频
            </el-button>
          </div>
        </el-tab-pane>

        <el-tab-pane label="音频提取" name="audio">
          <div class="format-list">
            <div
              v-for="fmt in videoInfo.audio_formats"
              :key="fmt.format_id"
              class="format-item audio-item"
              :class="{ selected: selectedAudio === fmt.format_id }"
              @click="selectedAudio = fmt.format_id"
            >
              <div class="format-info">
                <span class="resolution">音频</span>
                <span class="format-note">{{ fmt.format_note }}</span>
                <span class="ext">{{ fmt.ext }}</span>
              </div>
              <div class="format-size">
                <el-icon><Headset /></el-icon>
                <span v-if="fmt.filesize_mb">{{ fmt.filesize_mb }} MB</span>
                <span v-else>未知大小</span>
              </div>
            </div>
          </div>
          <div class="download-actions">
            <el-button
              type="success"
              size="large"
              :loading="downloading"
              :disabled="!selectedAudio"
              @click="handleAudioDownload"
            >
              <el-icon class="mr-1"><Headset /></el-icon>
              提取音频
            </el-button>
          </div>
        </el-tab-pane>
      </el-tabs>
    </div>

    <div v-if="downloadResult" class="result-section">
      <el-result
        :icon="downloadResult.success ? 'success' : 'error'"
        :title="downloadResult.success ? '下载成功' : '下载失败'"
        :sub-title="downloadResult.message || ''"
      >
        <template #extra v-if="downloadResult.success && downloadResult.url">
          <el-button type="primary" @click="downloadFile(downloadResult.url)">
            <el-icon class="mr-1"><Download /></el-icon>
            保存文件
          </el-button>
        </template>
      </el-result>
    </div>
  </div>
</template>

<script setup>
import { ref } from 'vue'
import { ElMessage } from 'element-plus'
import { videoApi } from '../api'

const videoUrl = ref('')
const parsing = ref(false)
const downloading = ref(false)
const videoInfo = ref(null)
const errorMessage = ref('')
const downloadTab = ref('video')
const selectedFormat = ref('')
const selectedAudio = ref('')
const downloadResult = ref(null)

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

const handleParse = async () => {
  if (!videoUrl.value.trim()) {
    ElMessage.warning('请输入视频链接')
    return
  }

  parsing.value = true
  errorMessage.value = ''
  videoInfo.value = null
  downloadResult.value = null

  try {
    const res = await videoApi.parse(videoUrl.value.trim())
    if (res.data.success) {
      videoInfo.value = res.data.data
      if (videoInfo.value.video_formats.length > 0) {
        selectedFormat.value = videoInfo.value.video_formats[0].format_id
      }
      if (videoInfo.value.audio_formats.length > 0) {
        selectedAudio.value = videoInfo.value.audio_formats[0].format_id
      }
      ElMessage.success('解析成功')
    }
  } catch (error) {
    errorMessage.value = error.response?.data?.detail || '解析失败，请检查链接是否正确'
    ElMessage.error(errorMessage.value)
  } finally {
    parsing.value = false
  }
}

const handleDownload = async () => {
  if (!selectedFormat.value) {
    ElMessage.warning('请选择视频格式')
    return
  }

  downloading.value = true
  downloadResult.value = null

  try {
    const res = await videoApi.download({
      url: videoUrl.value.trim(),
      title: videoInfo.value.title,
      format_id: selectedFormat.value,
      audio_only: false,
    })

    if (res.data.success) {
      downloadResult.value = {
        success: true,
        message: '视频下载完成',
        url: res.data.data.download_url,
      }
      ElMessage.success('下载成功')
    }
  } catch (error) {
    downloadResult.value = {
      success: false,
      message: error.response?.data?.detail || '下载失败',
    }
    ElMessage.error('下载失败')
  } finally {
    downloading.value = false
  }
}

const handleAudioDownload = async () => {
  downloading.value = true
  downloadResult.value = null

  try {
    const res = await videoApi.download({
      url: videoUrl.value.trim(),
      title: videoInfo.value.title,
      format_id: selectedAudio.value,
      audio_only: true,
    })

    if (res.data.success) {
      downloadResult.value = {
        success: true,
        message: '音频提取完成',
        url: res.data.data.download_url,
      }
      ElMessage.success('音频提取成功')
    }
  } catch (error) {
    downloadResult.value = {
      success: false,
      message: error.response?.data?.detail || '提取失败',
    }
    ElMessage.error('提取失败')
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
.single-download {
  padding: 10px 0;
}

.input-section {
  margin-bottom: 20px;
}

.error-section {
  margin-bottom: 20px;
}

.video-info-section {
  margin-bottom: 20px;
}

.video-card {
  display: flex;
  gap: 20px;
}

.video-thumbnail {
  width: 240px;
  height: 160px;
  flex-shrink: 0;
  border-radius: 8px;
  overflow: hidden;
  background: #f5f5f5;
}

.image-placeholder {
  height: 100%;
  display: flex;
  flex-direction: column;
  align-items: center;
  justify-content: center;
  color: #999;
  gap: 8px;
}

.video-details {
  flex: 1;
  min-width: 0;
}

.video-title {
  font-size: 18px;
  font-weight: 600;
  margin: 0 0 10px 0;
  display: -webkit-box;
  -webkit-line-clamp: 2;
  -webkit-box-orient: vertical;
  overflow: hidden;
}

.video-meta {
  display: flex;
  align-items: center;
  gap: 12px;
  margin-bottom: 10px;
  font-size: 13px;
  color: #666;
}

.video-meta .uploader,
.video-meta .duration {
  display: flex;
  align-items: center;
  gap: 4px;
}

.video-description {
  font-size: 13px;
  color: #999;
  display: -webkit-box;
  -webkit-line-clamp: 2;
  -webkit-box-orient: vertical;
  overflow: hidden;
  margin: 0;
}

.download-section {
  margin-bottom: 20px;
}

.format-list {
  display: grid;
  grid-template-columns: repeat(auto-fill, minmax(200px, 1fr));
  gap: 12px;
  margin-bottom: 20px;
}

.format-item {
  padding: 12px;
  border: 2px solid #e4e7ed;
  border-radius: 8px;
  cursor: pointer;
  transition: all 0.2s;
}

.format-item:hover {
  border-color: #667eea;
}

.format-item.selected {
  border-color: #667eea;
  background: linear-gradient(135deg, rgba(102, 126, 234, 0.1), rgba(118, 75, 162, 0.1));
}

.format-item.audio-item.selected {
  border-color: #67c23a;
  background: rgba(103, 194, 58, 0.1);
}

.format-info {
  display: flex;
  flex-direction: column;
  gap: 4px;
  margin-bottom: 8px;
}

.resolution {
  font-size: 16px;
  font-weight: 600;
  color: #303133;
}

.fps {
  font-size: 12px;
  color: #667eea;
}

.format-note {
  font-size: 12px;
  color: #909399;
}

.ext {
  font-size: 12px;
  color: #67c23a;
}

.format-size {
  display: flex;
  align-items: center;
  gap: 4px;
  font-size: 12px;
  color: #606266;
}

.download-actions {
  display: flex;
  justify-content: center;
}

.download-tabs {
  margin-bottom: 20px;
}

.result-section {
  margin-top: 20px;
}
</style>
