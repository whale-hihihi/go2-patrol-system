<script setup lang="ts">
import { ref, onMounted } from 'vue'
import api from '@/composables/useApi'
import { fetchParams, updateParam, fetchUsers } from '@/composables/useBackendApi'

const activeTab = ref<'system' | 'users' | 'network'>('system')
const saving = ref(false)

// System params
interface ParamEntry { key: string; value: any; section: string; description: string }
const params = ref<ParamEntry[]>([])

onMounted(async () => {
  try {
    const data = await fetchParams()
    params.value = data.map((p: any) => ({
      key: p.param_key,
      value: p.param_value,
      section: p.param_section,
      description: p.description || '',
    }))
  } catch { /* ignore */ }
})

const paramSections = ref<string[]>([])
function groupedParams() {
  const sections: Record<string, ParamEntry[]> = {}
  for (const p of params.value) {
    if (!sections[p.section]) sections[p.section] = []
    sections[p.section].push(p)
  }
  return sections
}

async function saveParams() {
  saving.value = true
  try {
    for (const p of params.value) {
      await updateParam(p.key, p.value)
    }
  } catch { /* ignore */ }
  saving.value = false
}

const sectionLabels: Record<string, string> = {
  perception: '感知配置',
  patrol: '巡逻参数',
  alert: '告警参数',
  communication: '通信配置',
}

// Users
const users = ref<any[]>([])
const showCreateUser = ref(false)
const editingUserId = ref<string | null>(null)
const userForm = ref({ username: '', display_name: '', password: '', role: 'OPERATOR' })
const userFormError = ref('')
const showChangePassword = ref(false)
const passwordForm = ref({ old_password: '', new_password: '', confirm_password: '' })
const passwordError = ref('')
const passwordSuccess = ref('')

async function loadUsers() {
  try { users.value = await fetchUsers() } catch { /* ignore */ }
}

onMounted(loadUsers)

function userRoleLabel(role: string) {
  const m: Record<string, string> = { ADMIN: '管理员', COMMANDER: '指挥员', OPERATOR: '操作员' }
  return m[role] || role
}

function startCreateUser() {
  userForm.value = { username: '', display_name: '', password: '', role: 'OPERATOR' }
  userFormError.value = ''
  showCreateUser.value = true
}

function startEditUser(user: any) {
  editingUserId.value = user.id
  userForm.value = { username: user.username, display_name: user.display_name || '', password: '', role: user.role }
  userFormError.value = ''
}

function cancelEdit() {
  showCreateUser.value = false
  editingUserId.value = null
  userFormError.value = ''
}

async function submitCreateUser() {
  userFormError.value = ''
  if (!userForm.value.username || !userForm.value.password) {
    userFormError.value = '用户名和密码必填'
    return
  }
  try {
    await api.post('/auth/register', {
      username: userForm.value.username,
      display_name: userForm.value.display_name || userForm.value.username,
      password: userForm.value.password,
      role: userForm.value.role,
    })
    showCreateUser.value = false
    await loadUsers()
  } catch (e: any) {
    userFormError.value = e.response?.data?.detail || '创建失败'
  }
}

async function submitEditUser() {
  userFormError.value = ''
  try {
    await api.put(`/settings/users/${editingUserId.value}`, {
      display_name: userForm.value.display_name,
      role: userForm.value.role,
    })
    editingUserId.value = null
    await loadUsers()
  } catch (e: any) {
    userFormError.value = e.response?.data?.detail || '更新失败'
  }
}

async function toggleUserActive(user: any) {
  try {
    await api.put(`/settings/users/${user.id}`, { is_active: !user.is_active })
    await loadUsers()
  } catch { /* ignore */ }
}

async function changePassword() {
  passwordError.value = ''
  passwordSuccess.value = ''
  if (passwordForm.value.new_password !== passwordForm.value.confirm_password) {
    passwordError.value = '两次密码不一致'
    return
  }
  if (passwordForm.value.new_password.length < 6) {
    passwordError.value = '密码至少6位'
    return
  }
  try {
    await api.post('/auth/change-password', {
      old_password: passwordForm.value.old_password,
      new_password: passwordForm.value.new_password,
    })
    passwordSuccess.value = '密码修改成功'
    passwordForm.value = { old_password: '', new_password: '', confirm_password: '' }
    setTimeout(() => { showChangePassword.value = false; passwordSuccess.value = '' }, 2000)
  } catch (e: any) {
    passwordError.value = e.response?.data?.detail || '修改失败'
  }
}
</script>

<template>
  <div class="space-y-5">
    <div class="flex items-center justify-between">
      <div>
        <h1 class="text-xl font-bold tracking-widest text-text-primary">系统设置</h1>
        <p class="text-xs text-text-muted font-mono tracking-wider mt-0.5">SYSTEM CONFIGURATION</p>
      </div>
      <button @click="showChangePassword = true" class="btn-tactical text-xs">
        修改密码
      </button>
    </div>

    <!-- Tabs -->
    <div class="flex gap-1 border-b border-border">
      <button v-for="tab in (['system', 'users', 'network'] as const)" :key="tab"
        class="px-4 py-2 text-xs font-bold tracking-wider uppercase transition-colors border-b-2 -mb-px"
        :class="activeTab === tab ? 'text-accent-cyan border-accent-cyan' : 'text-text-muted border-transparent hover:text-text-secondary'"
        @click="activeTab = tab">
        {{ tab === 'system' ? '系统参数' : tab === 'users' ? '用户管理' : '网络配置' }}
      </button>
    </div>

    <!-- System settings -->
    <div v-if="activeTab === 'system'" class="space-y-4">
      <div v-for="(entries, section) in groupedParams()" :key="section" class="panel corner-marks">
        <div class="panel-header">
          <span>{{ sectionLabels[section] || section }}</span>
          <span class="text-[10px] font-mono text-text-muted">{{ entries.length }} PARAMS</span>
        </div>
        <div class="panel-body">
          <div class="grid grid-cols-2 gap-4">
            <div v-for="p in entries" :key="p.key">
              <label class="block text-xs text-text-secondary mb-2 tracking-wider uppercase">{{ p.description || p.key }}</label>
              <input v-model="p.value" class="input-tactical font-mono" />
            </div>
          </div>
        </div>
      </div>
      <div class="flex justify-end">
        <button class="btn-tactical primary" @click="saveParams" :disabled="saving">
          {{ saving ? '保存中...' : '保存设置' }}
        </button>
      </div>
    </div>

    <!-- User management -->
    <div v-if="activeTab === 'users'" class="space-y-4">
      <!-- Create user form -->
      <div v-if="showCreateUser" class="panel corner-marks border-accent-cyan/30">
        <div class="panel-header"><span>新建用户</span></div>
        <div class="panel-body space-y-3">
          <div class="grid grid-cols-2 gap-4">
            <div>
              <label class="block text-[10px] text-text-muted font-mono mb-1">用户名</label>
              <input v-model="userForm.username" class="input-tactical text-xs" placeholder="username" />
            </div>
            <div>
              <label class="block text-[10px] text-text-muted font-mono mb-1">显示名</label>
              <input v-model="userForm.display_name" class="input-tactical text-xs" placeholder="张三" />
            </div>
            <div>
              <label class="block text-[10px] text-text-muted font-mono mb-1">密码</label>
              <input v-model="userForm.password" type="password" class="input-tactical text-xs" />
            </div>
            <div>
              <label class="block text-[10px] text-text-muted font-mono mb-1">角色</label>
              <select v-model="userForm.role" class="input-tactical text-xs">
                <option value="OPERATOR">操作员</option>
                <option value="COMMANDER">指挥员</option>
                <option value="ADMIN">管理员</option>
              </select>
            </div>
          </div>
          <div v-if="userFormError" class="text-accent-red text-xs font-mono">{{ userFormError }}</div>
          <div class="flex gap-2 justify-end">
            <button @click="cancelEdit" class="btn-tactical text-xs">取消</button>
            <button @click="submitCreateUser" class="btn-tactical primary text-xs">创建</button>
          </div>
        </div>
      </div>

      <!-- User list -->
      <div class="panel corner-marks">
        <div class="panel-header">
          <span>用户列表</span>
          <div class="flex items-center gap-3">
            <span class="text-[10px] font-mono text-text-muted">{{ users.length }} USERS</span>
            <button @click="startCreateUser" class="btn-tactical text-[10px] !px-2 !py-1" v-if="!showCreateUser">+ 新建</button>
          </div>
        </div>
        <div class="overflow-x-auto">
          <table class="data-table">
            <thead>
              <tr>
                <th>用户名</th>
                <th>显示名</th>
                <th>角色</th>
                <th>最后登录</th>
                <th>状态</th>
                <th>操作</th>
              </tr>
            </thead>
            <tbody>
              <tr v-for="user in users" :key="user.id">
                <template v-if="editingUserId === user.id">
                  <td class="font-medium">{{ user.username }}</td>
                  <td><input v-model="userForm.display_name" class="input-tactical text-xs !w-28" /></td>
                  <td>
                    <select v-model="userForm.role" class="input-tactical text-xs !w-auto">
                      <option value="OPERATOR">操作员</option>
                      <option value="COMMANDER">指挥员</option>
                      <option value="ADMIN">管理员</option>
                    </select>
                  </td>
                  <td class="font-mono text-xs text-text-secondary">{{ user.last_login_at || '-' }}</td>
                  <td>
                    <span class="status-dot" :class="user.is_active ? 'online' : 'offline'"></span>
                  </td>
                  <td>
                    <div class="flex gap-1">
                      <button @click="submitEditUser" class="text-[10px] text-accent-cyan font-mono hover:underline">保存</button>
                      <button @click="cancelEdit" class="text-[10px] text-text-muted font-mono hover:underline">取消</button>
                    </div>
                    <div v-if="userFormError" class="text-accent-red text-[10px] font-mono mt-1">{{ userFormError }}</div>
                  </td>
                </template>
                <template v-else>
                  <td class="font-medium">{{ user.username }}</td>
                  <td class="text-text-secondary">{{ user.display_name || '-' }}</td>
                  <td>
                    <span class="text-[10px] font-mono px-2 py-0.5 border"
                      :class="user.role === 'ADMIN' ? 'text-accent-purple border-accent-purple/20' : user.role === 'COMMANDER' ? 'text-accent-cyan border-accent-cyan/20' : 'text-text-secondary border-border'">
                      {{ userRoleLabel(user.role) }}
                    </span>
                  </td>
                  <td class="font-mono text-xs text-text-secondary">{{ user.last_login_at || '-' }}</td>
                  <td>
                    <span class="status-dot" :class="user.is_active ? 'online' : 'offline'"></span>
                  </td>
                  <td>
                    <div class="flex gap-1">
                      <button @click="startEditUser(user)" class="text-[10px] text-accent-cyan font-mono hover:underline">编辑</button>
                      <button @click="toggleUserActive(user)" class="text-[10px] font-mono hover:underline"
                        :class="user.is_active ? 'text-accent-yellow' : 'text-accent-green'">
                        {{ user.is_active ? '禁用' : '启用' }}
                      </button>
                    </div>
                  </td>
                </template>
              </tr>
            </tbody>
          </table>
          <div v-if="users.length === 0" class="text-center text-text-muted text-xs py-6 font-mono">
            NEED ADMIN ROLE
          </div>
        </div>
      </div>
    </div>

    <!-- Network config -->
    <div v-if="activeTab === 'network'" class="panel corner-marks">
      <div class="panel-header"><span>网络状态</span></div>
      <div class="panel-body space-y-3">
        <div class="grid grid-cols-3 gap-4">
          <div class="border border-border p-4">
            <div class="text-[10px] text-text-muted font-mono uppercase tracking-wider mb-1">App Server</div>
            <div class="flex items-center gap-2">
              <span class="status-dot online"></span>
              <span class="font-mono text-sm text-accent-green">:8000</span>
            </div>
          </div>
          <div class="border border-border p-4">
            <div class="text-[10px] text-text-muted font-mono uppercase tracking-wider mb-1">Comm Server</div>
            <div class="flex items-center gap-2">
              <span class="status-dot" :class="'offline'"></span>
              <span class="font-mono text-sm text-text-muted">:8001</span>
            </div>
          </div>
          <div class="border border-border p-4">
            <div class="text-[10px] text-text-muted font-mono uppercase tracking-wider mb-1">DDS Bridge</div>
            <div class="flex items-center gap-2">
              <span class="status-dot offline"></span>
              <span class="font-mono text-sm text-text-muted">OFFLINE</span>
            </div>
          </div>
        </div>
        <div class="grid grid-cols-3 gap-4 mt-4">
          <div class="border border-border p-4">
            <div class="text-[10px] text-text-muted font-mono uppercase tracking-wider mb-1">MySQL</div>
            <div class="flex items-center gap-2">
              <span class="status-dot online"></span>
              <span class="font-mono text-sm text-accent-green">:3306</span>
            </div>
          </div>
          <div class="border border-border p-4">
            <div class="text-[10px] text-text-muted font-mono uppercase tracking-wider mb-1">MongoDB</div>
            <div class="flex items-center gap-2">
              <span class="status-dot online"></span>
              <span class="font-mono text-sm text-accent-green">:27017</span>
            </div>
          </div>
          <div class="border border-border p-4">
            <div class="text-[10px] text-text-muted font-mono uppercase tracking-wider mb-1">Redis</div>
            <div class="flex items-center gap-2">
              <span class="status-dot online"></span>
              <span class="font-mono text-sm text-accent-green">:6379</span>
            </div>
          </div>
        </div>
      </div>
    </div>

    <!-- Change password modal -->
    <div v-if="showChangePassword" class="fixed inset-0 bg-black/60 flex items-center justify-center z-50" @click.self="showChangePassword = false">
      <div class="panel w-96">
        <div class="panel-header"><span>修改密码</span></div>
        <div class="panel-body space-y-3">
          <div>
            <label class="block text-[10px] text-text-muted font-mono mb-1">旧密码</label>
            <input v-model="passwordForm.old_password" type="password" class="input-tactical text-xs w-full" />
          </div>
          <div>
            <label class="block text-[10px] text-text-muted font-mono mb-1">新密码</label>
            <input v-model="passwordForm.new_password" type="password" class="input-tactical text-xs w-full" />
          </div>
          <div>
            <label class="block text-[10px] text-text-muted font-mono mb-1">确认新密码</label>
            <input v-model="passwordForm.confirm_password" type="password" class="input-tactical text-xs w-full" />
          </div>
          <div v-if="passwordError" class="text-accent-red text-xs font-mono">{{ passwordError }}</div>
          <div v-if="passwordSuccess" class="text-accent-green text-xs font-mono">{{ passwordSuccess }}</div>
          <div class="flex gap-2 justify-end pt-2">
            <button @click="showChangePassword = false" class="btn-tactical text-xs">取消</button>
            <button @click="changePassword" class="btn-tactical primary text-xs">确认修改</button>
          </div>
        </div>
      </div>
    </div>
  </div>
</template>
