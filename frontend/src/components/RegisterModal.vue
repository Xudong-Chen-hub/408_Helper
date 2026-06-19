<script setup lang="ts">
import { ref, onMounted, onUnmounted } from 'vue'
import { useAuthStore } from '@/stores/auth'

const emit = defineEmits<{ close: []; switchToLogin: [] }>()
const auth = useAuthStore()

const name = ref('')
const email = ref('')
const password = ref('')
const confirmPw = ref('')
const showPw = ref(false)
const error = ref('')

const brandCanvas = ref<HTMLCanvasElement | null>(null)
const interactionLevel = ref(0)

let typingTimer: ReturnType<typeof setTimeout> | null = null
function onInputActivity() {
  interactionLevel.value = Math.min(1, interactionLevel.value + 0.15)
  if (typingTimer) clearTimeout(typingTimer)
  typingTimer = setTimeout(() => {
    const decay = setInterval(() => {
      interactionLevel.value = Math.max(0, interactionLevel.value - 0.02)
      if (interactionLevel.value <= 0) clearInterval(decay)
    }, 80)
  }, 1500)
}

async function register() {
  error.value = ''
  if (!name.value.trim() || !email.value.trim() || !password.value.trim()) {
    error.value = '请填写所有必填字段'
    return
  }
  if (password.value !== confirmPw.value) {
    error.value = '两次密码不一致'
    return
  }
  if (password.value.length < 6) {
    error.value = '密码长度至少 6 位'
    return
  }
  const err = await auth.register(name.value, email.value, password.value)
  if (err) {
    error.value = err
    return
  }
  emit('close')
}

// ── Particle Engine (same as LoginModal) ──
interface Particle {
  x: number; y: number
  angle: number; radius: number; speed: number
  size: number; opacity: number; seed: number
}
let particles: Particle[] = []
let raf = 0
let time = 0

function initParticles(_w: number, _h: number) {
  particles = []
  for (let i = 0; i < 45; i++) {
    const ringIndex = Math.floor(i / 8)
    const baseRadius = 30 + ringIndex * 28 + Math.random() * 20
    particles.push({
      x: 0, y: 0,
      angle: Math.random() * Math.PI * 2,
      radius: baseRadius,
      speed: 0.3 + Math.random() * 0.7,
      size: 1.5 + Math.random() * 3,
      opacity: 0.25 + Math.random() * 0.35,
      seed: Math.random() * 1000,
    })
  }
}

function drawParticle(ctx: CanvasRenderingContext2D, p: Particle, glow: number) {
  const alpha = p.opacity * (0.6 + glow * 0.4)
  const haloR = p.size * (2 + glow * 1.5)
  const halo = ctx.createRadialGradient(p.x, p.y, 0, p.x, p.y, haloR)
  halo.addColorStop(0, `rgba(150,210,140,${alpha * 0.9})`)
  halo.addColorStop(0.5, `rgba(107,155,94,${alpha * 0.3})`)
  halo.addColorStop(1, 'rgba(107,155,94,0)')
  ctx.fillStyle = halo
  ctx.beginPath(); ctx.arc(p.x, p.y, haloR, 0, Math.PI * 2); ctx.fill()
  ctx.fillStyle = `rgba(200,240,190,${alpha})`
  ctx.beginPath(); ctx.arc(p.x, p.y, p.size, 0, Math.PI * 2); ctx.fill()
}

function drawCore(ctx: CanvasRenderingContext2D, cx: number, cy: number, glow: number) {
  const r = 14 + glow * 6; const alpha = 0.5 + glow * 0.4
  const g1 = ctx.createRadialGradient(cx, cy, r * 0.3, cx, cy, r * 3)
  g1.addColorStop(0, `rgba(150,210,140,${alpha})`)
  g1.addColorStop(0.4, `rgba(107,155,94,${alpha * 0.4})`)
  g1.addColorStop(1, 'rgba(107,155,94,0)')
  ctx.fillStyle = g1; ctx.beginPath(); ctx.arc(cx, cy, r * 3, 0, Math.PI * 2); ctx.fill()
  const g2 = ctx.createRadialGradient(cx, cy, 0, cx, cy, r)
  g2.addColorStop(0, `rgba(220,250,210,${alpha * 1.3})`)
  g2.addColorStop(0.5, `rgba(130,185,120,${alpha})`)
  g2.addColorStop(1, `rgba(80,130,70,${alpha * 0.2})`)
  ctx.fillStyle = g2; ctx.beginPath(); ctx.arc(cx, cy, r, 0, Math.PI * 2); ctx.fill()
  ctx.fillStyle = `rgba(240,255,230,${Math.min(1, alpha * 1.5)})`
  ctx.beginPath(); ctx.arc(cx, cy, r * 0.3, 0, Math.PI * 2); ctx.fill()
}

function drawConnection(ctx: CanvasRenderingContext2D, a: Particle, b: Particle, glow: number) {
  const dist = Math.hypot(a.x - b.x, a.y - b.y)
  const maxDist = 80 + glow * 40
  if (dist > maxDist) return
  const alpha = (1 - dist / maxDist) * 0.22 * (0.5 + glow * 0.5)
  ctx.strokeStyle = `rgba(130,190,120,${alpha})`
  ctx.lineWidth = 0.6 + glow * 0.4
  ctx.beginPath(); ctx.moveTo(a.x, a.y); ctx.lineTo(b.x, b.y); ctx.stroke()
}

function animate() {
  const canvas = brandCanvas.value
  if (!canvas) { raf = requestAnimationFrame(animate); return }
  const ctx = canvas.getContext('2d')
  if (!ctx) return
  const w = canvas.width; const h = canvas.height
  const cx = w / 2; const cy = h / 2
  time += 0.016; const glow = interactionLevel.value
  ctx.clearRect(0, 0, w, h)

  // Background
  const bg = ctx.createRadialGradient(cx, cy, 0, cx, cy, w * 0.8)
  bg.addColorStop(0, `rgba(107,155,94,${0.03 + glow * 0.04})`)
  bg.addColorStop(1, 'rgba(107,155,94,0)')
  ctx.fillStyle = bg; ctx.fillRect(0, 0, w, h)

  const orbitSpeed = 1 + glow * 2.5
  for (const p of particles) {
    p.angle += (p.speed * 0.008) * orbitSpeed
    const wobble = Math.sin(time * 1.5 + p.seed) * glow * 8
    const r = p.radius - glow * 8
    p.x = cx + Math.cos(p.angle) * (r + wobble)
    p.y = cy + Math.sin(p.angle) * (r * 0.75 + wobble * 0.6)
  }
  for (let i = 0; i < particles.length; i++)
    for (let j = i + 1; j < particles.length; j++)
      drawConnection(ctx, particles[i], particles[j], glow)
  for (const p of particles) drawParticle(ctx, p, glow)
  drawCore(ctx, cx, cy, glow)
  raf = requestAnimationFrame(animate)
}

let resizeObserver: ResizeObserver | null = null
onMounted(() => {
  const canvas = brandCanvas.value
  if (!canvas) return
  const parent = canvas.parentElement
  if (!parent) return
  const resize = () => {
    const rect = parent.getBoundingClientRect()
    canvas.width = rect.width * 2; canvas.height = rect.height * 2
    canvas.style.width = rect.width + 'px'; canvas.style.height = rect.height + 'px'
    initParticles(canvas.width, canvas.height)
  }
  resizeObserver = new ResizeObserver(resize)
  resizeObserver.observe(parent)
  resize()
  raf = requestAnimationFrame(animate)
})
onUnmounted(() => {
  cancelAnimationFrame(raf)
  resizeObserver?.disconnect()
})
</script>

<template>
  <Teleport to="body">
    <Transition name="modal">
      <div class="reg-overlay" @click.self="emit('close')">
        <div class="reg-modal-wide">
          <button class="reg-close" @click="emit('close')">&times;</button>
          <!-- Brand side — same Canvas particles -->
          <div class="reg-brand">
            <canvas ref="brandCanvas" class="reg-canvas" />
            <div class="reg-brand-content">
              <div class="reg-avatar">R</div>
              <h2 class="reg-brand-name">加入 RAG-DocTalk</h2>
              <p class="reg-tagline">创建账户，开始构建你的知识库</p>
              <div class="reg-features">
                <span class="rf-item">上传文档，即刻问答</span>
                <span class="rf-item">精准引用，逐句溯源</span>
                <span class="rf-item">多模态输出，自由创作</span>
              </div>
            </div>
          </div>
          <!-- Form side -->
          <div class="reg-form-side">
            <h3 class="reg-form-title">创建账户</h3>
            <p class="reg-form-desc">填写信息注册 RAG-DocTalk</p>
            <div class="reg-field" style="--i:1">
              <input v-model="name" type="text" placeholder="用户名" class="reg-input" @input="onInputActivity" @focus="onInputActivity" />
              <span class="reg-input-beam" />
            </div>
            <div class="reg-field" style="--i:2">
              <input v-model="email" type="email" placeholder="邮箱地址" class="reg-input" @input="onInputActivity" @focus="onInputActivity" />
              <span class="reg-input-beam" />
            </div>
            <div class="reg-field" style="--i:3">
              <div class="reg-pw-wrap">
                <input v-model="password" :type="showPw ? 'text' : 'password'" placeholder="密码（至少 6 位）" class="reg-input" @input="onInputActivity" @focus="onInputActivity" />
                <button type="button" class="reg-eye" @click="showPw = !showPw">
                  <svg v-if="showPw" width="18" height="18" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round"><path d="M17.94 17.94A10.07 10.07 0 0 1 12 20c-7 0-11-8-11-8a18.45 18.45 0 0 1 5.06-5.94M9.9 4.24A9.12 9.12 0 0 1 12 4c7 0 11 8 11 8a18.5 18.5 0 0 1-2.16 3.19m-6.72-1.07a3 3 0 1 1-4.24-4.24"/><line x1="1" y1="1" x2="23" y2="23"/></svg>
                  <svg v-else width="18" height="18" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round"><path d="M1 12s4-8 11-8 11 8 11 8-4 8-11 8-11-8-11-8z"/><circle cx="12" cy="12" r="3"/></svg>
                </button>
              </div>
              <span class="reg-input-beam" />
            </div>
            <div class="reg-field" style="--i:4">
              <div class="reg-pw-wrap">
                <input v-model="confirmPw" :type="showPw ? 'text' : 'password'" placeholder="确认密码" class="reg-input" @input="onInputActivity" @focus="onInputActivity" @keyup.enter="register" />
              </div>
              <span class="reg-input-beam" />
            </div>
            <p v-if="error" class="reg-error">{{ error }}</p>
            <div class="reg-field" style="--i:5">
              <button class="reg-btn" @click="register"><span class="reg-btn-text">注册</span></button>
            </div>
            <p class="reg-switch">
              已有账户？<button class="link-btn" @click="emit('switchToLogin')">立即登录</button>
            </p>
          </div>
        </div>
      </div>
    </Transition>
  </Teleport>
</template>

<style scoped>
.reg-overlay {
  position: fixed; inset: 0; z-index: 100;
  display: flex; align-items: center; justify-content: center;
  background: rgba(27,29,26,0.4);
  backdrop-filter: blur(8px);
}
.reg-modal-wide {
  position: relative; display: flex;
  width: 740px; min-height: 520px;
  background: var(--brand-bg-surface);
  border-radius: 18px;
  box-shadow: 0 0 0 1px var(--brand-border), 0 20px 70px rgba(27,29,26,0.1);
  overflow: hidden;
}
.reg-close {
  position: absolute; top: 14px; right: 14px; z-index: 5;
  width: 32px; height: 32px;
  display: flex; align-items: center; justify-content: center;
  background: none; border: none;
  font-size: 22px; color: var(--brand-ink-secondary);
  cursor: pointer; border-radius: 6px;
  transition: background .2s, color .2s;
}
.reg-close:hover { background: var(--brand-bg-hover); color: var(--brand-ink-primary); }

/* Brand side */
.reg-brand {
  position: relative; flex: 1;
  background: linear-gradient(160deg, rgba(40,70,35,0.93) 0%, rgba(55,90,45,0.94) 100%);
  display: flex; align-items: center; justify-content: center;
  padding: 48px 36px; overflow: hidden;
}
.reg-canvas {
  position: absolute; inset: 0;
  width: 100%; height: 100%;
  pointer-events: none;
}
.reg-brand-content {
  position: relative; z-index: 1;
  text-align: center; pointer-events: none;
}
.reg-avatar {
  width: 56px; height: 56px;
  border-radius: 50%;
  background: var(--brand-accent);
  color: #fff;
  display: flex; align-items: center; justify-content: center;
  font-size: 24px; font-weight: 700;
  font-family: var(--brand-font-display);
  margin: 0 auto 20px;
  opacity: 0;
  animation: regAvatarIn .5s ease-out .1s forwards;
}
@keyframes regAvatarIn {
  from { opacity: 0; transform: scale(.5) translateY(10px); }
  to { opacity: 1; transform: scale(1) translateY(0); }
}
.reg-brand-name {
  font-family: var(--brand-font-display);
  font-size: 22px; font-weight: 700;
  color: rgba(230,245,225,0.9);
  margin: 0 0 8px;
}
.reg-tagline {
  font-size: 14px;
  color: rgba(180,210,175,0.7);
  margin: 0 0 32px;
  line-height: 1.5;
}
.reg-features { display: flex; flex-direction: column; gap: 10px; }
.rf-item {
  font-size: 13px;
  color: rgba(150,195,145,0.65);
  font-weight: 500;
}
.rf-item::before { content: '·  '; }

/* Form side */
.reg-form-side {
  flex: 1;
  padding: 48px 40px;
  display: flex; flex-direction: column;
  justify-content: center;
}
.reg-form-title {
  font-family: var(--brand-font-display);
  font-size: 26px; font-weight: 600;
  color: var(--brand-ink-primary);
  margin: 0 0 6px;
}
.reg-form-desc {
  font-size: 14px; color: var(--brand-ink-secondary);
  margin: 0 0 28px;
}
.reg-field {
  margin-bottom: 14px;
  position: relative; overflow: hidden;
  border-radius: 8px;
  opacity: 0;
  animation: regItemIn .45s ease-out forwards;
  animation-delay: calc(var(--i,1) * .1s + .1s);
}
@keyframes regItemIn {
  from { opacity: 0; transform: translateY(8px); }
  to { opacity: 1; transform: translateY(0); }
}
.reg-input {
  width: 100%; padding: 13px 14px;
  font-size: 15px; font-family: var(--brand-font-body);
  border: 1px solid var(--brand-border);
  border-radius: 8px;
  background: var(--brand-bg-root);
  color: var(--brand-ink-primary);
  outline: none; box-sizing: border-box;
  position: relative; z-index: 1;
  transition: border-color .3s;
}
.reg-input:focus { border-color: var(--brand-accent); }
.reg-input-beam {
  position: absolute; top: 50%; left: -80%;
  width: 60%; height: 200%;
  transform: translateY(-50%) rotate(15deg);
  background: linear-gradient(90deg, transparent 0%, rgba(107,155,94,0.08) 50%, transparent 100%);
  pointer-events: none;
  transition: left .6s cubic-bezier(.22,.61,.36,1);
  z-index: 0;
}
.reg-input:focus ~ .reg-input-beam { left: 120%; }
.reg-pw-wrap { position: relative; }
.reg-pw-wrap .reg-input { padding-right: 44px; }
.reg-eye {
  position: absolute; right: 6px; top: 50%;
  transform: translateY(-50%);
  background: none; border: none;
  cursor: pointer; padding: 6px;
  z-index: 2; opacity: .4;
  transition: opacity .2s;
  color: var(--brand-ink-secondary);
}
.reg-eye:hover { opacity: 1; }
.reg-error {
  font-size: 13px; color: var(--brand-danger);
  margin: 4px 0 12px;
}
.reg-btn {
  width: 100%; padding: 13px;
  font-size: 16px; font-weight: 500;
  font-family: var(--brand-font-body);
  border: none; border-radius: 8px;
  background: var(--brand-accent);
  color: #fff;
  cursor: pointer;
  position: relative; overflow: hidden;
  transition: background .3s, transform .2s;
}
.reg-btn:hover { background: #7DA86F; transform: translateY(-1px); }
.reg-btn:active { transform: translateY(0) scale(.99); }
.reg-btn-text { position: relative; z-index: 1; }
.reg-btn::after {
  content: ''; position: absolute; inset: 0;
  background: linear-gradient(120deg, transparent 30%, rgba(255,255,255,.15) 50%, transparent 70%);
  transform: translateX(-100%); transition: none;
}
.reg-btn:hover::after {
  animation: regBtnSweep 1.8s ease-in-out infinite;
}
@keyframes regBtnSweep {
  0%   { transform: translateX(-100%); }
  40%  { transform: translateX(100%); }
  40.01%{ transform: translateX(-100%); }
  100% { transform: translateX(-100%); }
}
.reg-switch {
  text-align: center;
  font-size: 13px; color: var(--brand-ink-secondary);
  margin: 18px 0 0;
  opacity: 0;
  animation: regItemIn .45s ease-out .6s forwards;
}
.link-btn {
  background: none; border: none;
  color: var(--brand-accent);
  cursor: pointer; font-size: 13px;
  font-family: var(--brand-font-body);
  text-decoration: underline; padding: 0;
}
.modal-enter-active { transition: opacity .3s ease-out; }
.modal-leave-active { transition: opacity .18s ease-in; }
.modal-enter-from { opacity: 0; }
.modal-leave-to { opacity: 0; }
@media (prefers-reduced-motion: reduce) {
  .reg-canvas { display: none; }
  .reg-avatar, .reg-field { animation: none; opacity: 1; }
}
</style>
