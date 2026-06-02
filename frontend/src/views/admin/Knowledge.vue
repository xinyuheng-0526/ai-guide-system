<template>
  <div class="knowledge-page">
    <!-- 操作栏 -->
    <div class="action-bar">
      <div class="action-left">
        <button class="btn btn-primary" @click="showAddDialog = true">
          <svg viewBox="0 0 24 24" width="16" height="16" fill="none" stroke="currentColor" stroke-width="2"><line x1="12" y1="5" x2="12" y2="19"/><line x1="5" y1="12" x2="19" y2="12"/></svg>
          添加知识
        </button>
        <el-upload
          :auto-upload="false"
          :on-change="handleFileChange"
          :show-file-list="false"
          accept=".txt,.json,.docx"
        >
          <button class="btn btn-outline">
            <svg viewBox="0 0 24 24" width="16" height="16" fill="none" stroke="currentColor" stroke-width="2"><path d="M21 15v4a2 2 0 0 1-2 2H5a2 2 0 0 1-2-2v-4"/><polyline points="17 8 12 3 7 8"/><line x1="12" y1="3" x2="12" y2="15"/></svg>
            上传文档
          </button>
        </el-upload>
        <button class="btn btn-outline" @click="rebuildIndex" :disabled="rebuilding">
          <svg viewBox="0 0 24 24" width="16" height="16" fill="none" stroke="currentColor" stroke-width="2"><polyline points="23 4 23 10 17 10"/><path d="M20.49 15a9 9 0 1 1-2.12-9.36L23 10"/></svg>
          {{ rebuilding ? '重建中...' : '重建索引' }}
        </button>
      </div>
      <span class="doc-count">共 {{ documents.length }} 条知识</span>
    </div>

    <!-- 知识列表 -->
    <div class="knowledge-list">
      <div v-for="(doc, index) in documents" :key="index" class="knowledge-item">
        <div class="item-header">
          <span class="item-category" :class="doc.category">{{ getCategoryLabel(doc.category) }}</span>
          <span class="item-source">{{ doc.source || '手动添加' }}</span>
        </div>
        <p class="item-content">{{ doc.content }}</p>
      </div>
      <div v-if="documents.length === 0" class="empty-state">
        <svg viewBox="0 0 24 24" width="40" height="40" fill="none" stroke="#d1d5db" stroke-width="1.5"><path d="M14 2H6a2 2 0 0 0-2 2v16a2 2 0 0 0 2 2h12a2 2 0 0 0 2-2V8z"/><polyline points="14 2 14 8 20 8"/><line x1="16" y1="13" x2="8" y2="13"/><line x1="16" y1="17" x2="8" y2="17"/><polyline points="10 9 9 9 8 9"/></svg>
        <p>暂无知识条目</p>
      </div>
    </div>

    <!-- 添加弹窗 -->
    <el-dialog v-model="showAddDialog" title="添加知识条目" width="560px">
      <el-form :model="newDoc" label-width="80px">
        <el-form-item label="标题">
          <el-input v-model="newDoc.title" placeholder="知识标题" />
        </el-form-item>
        <el-form-item label="分类">
          <el-select v-model="newDoc.category">
            <el-option label="景点信息" value="spot" />
            <el-option label="游览指南" value="guide" />
            <el-option label="实用信息" value="info" />
            <el-option label="其他" value="general" />
          </el-select>
        </el-form-item>
        <el-form-item label="内容">
          <el-input
            v-model="newDoc.content"
            type="textarea"
            :rows="6"
            placeholder="请输入知识内容..."
          />
        </el-form-item>
      </el-form>
      <template #footer>
        <el-button @click="showAddDialog = false">取消</el-button>
        <el-button type="primary" @click="addKnowledge" :loading="adding">确定</el-button>
      </template>
    </el-dialog>
  </div>
</template>

<script setup>
import { ref, onMounted } from 'vue'
import { ElMessage } from 'element-plus'
import { knowledgeApi } from '../../api'

const documents = ref([])
const showAddDialog = ref(false)
const adding = ref(false)
const rebuilding = ref(false)
const newDoc = ref({ title: '', content: '', category: 'general' })

async function loadDocuments() {
  try {
    const { data } = await knowledgeApi.list()
    documents.value = data.documents || []
  } catch (err) {
    console.error('Load error:', err)
  }
}

async function addKnowledge() {
  if (!newDoc.value.title || !newDoc.value.content) {
    ElMessage.warning('请填写标题和内容')
    return
  }
  adding.value = true
  try {
    await knowledgeApi.add(newDoc.value)
    ElMessage.success('添加成功')
    showAddDialog.value = false
    newDoc.value = { title: '', content: '', category: 'general' }
    await loadDocuments()
  } catch (err) {
    ElMessage.error('添加失败')
  } finally {
    adding.value = false
  }
}

async function handleFileChange(file) {
  try {
    const { data } = await knowledgeApi.upload(file.raw)
    ElMessage.success(data.message || '上传成功')
    await loadDocuments()
  } catch (err) {
    ElMessage.error('上传失败')
  }
}

async function rebuildIndex() {
  rebuilding.value = true
  try {
    await knowledgeApi.rebuild()
    ElMessage.success('索引重建完成')
  } catch (err) {
    ElMessage.error('重建失败')
  } finally {
    rebuilding.value = false
  }
}

function getCategoryLabel(cat) {
  const map = { spot: '景点', guide: '指南', info: '实用', general: '通用' }
  return map[cat] || '通用'
}

onMounted(loadDocuments)
</script>

<style scoped>
.action-bar {
  display: flex;
  align-items: center;
  justify-content: space-between;
  margin-bottom: 20px;
}

.action-left {
  display: flex;
  gap: 8px;
  align-items: center;
}

.btn {
  display: inline-flex;
  align-items: center;
  gap: 6px;
  padding: 8px 16px;
  border-radius: var(--radius-sm);
  font-size: 13px;
  font-weight: 500;
  cursor: pointer;
  transition: all 0.2s;
  border: none;
  font-family: inherit;
}

.btn-primary {
  background: var(--primary);
  color: white;
  box-shadow: 0 2px 6px rgba(91, 106, 191, 0.25);
}

.btn-primary:hover {
  background: var(--primary-dark);
}

.btn-outline {
  background: var(--bg-card);
  color: var(--text-secondary);
  border: 1px solid var(--border);
}

.btn-outline:hover {
  border-color: var(--primary-light);
  color: var(--primary);
}

.btn:disabled {
  opacity: 0.5;
  cursor: not-allowed;
}

.doc-count {
  color: var(--text-muted);
  font-size: 13px;
}

.knowledge-list {
  display: flex;
  flex-direction: column;
  gap: 8px;
}

.knowledge-item {
  background: var(--bg-card);
  border-radius: var(--radius-sm);
  padding: 14px 18px;
  border: 1px solid var(--border);
  transition: box-shadow 0.2s;
}

.knowledge-item:hover {
  box-shadow: var(--shadow);
}

.item-header {
  display: flex;
  align-items: center;
  gap: 8px;
  margin-bottom: 8px;
}

.item-category {
  font-size: 11px;
  padding: 2px 8px;
  border-radius: 4px;
  font-weight: 500;
}

.item-category.spot { background: #eff6ff; color: #3b82f6; }
.item-category.guide { background: #f0fdf4; color: #22c55e; }
.item-category.info { background: #fffbeb; color: #f59e0b; }
.item-category.general { background: var(--bg-page); color: var(--text-muted); }

.item-source {
  color: var(--text-muted);
  font-size: 12px;
}

.item-content {
  font-size: 13px;
  color: var(--text-secondary);
  line-height: 1.6;
  display: -webkit-box;
  -webkit-line-clamp: 3;
  -webkit-box-orient: vertical;
  overflow: hidden;
}

.empty-state {
  display: flex;
  flex-direction: column;
  align-items: center;
  justify-content: center;
  padding: 60px 20px;
  color: var(--text-muted);
}

.empty-state p {
  margin-top: 12px;
  font-size: 14px;
}
</style>
