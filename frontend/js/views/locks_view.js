const BGLocksView = {
  props: ["refreshKey"],
  data() {
    return { active: [], events: [], contentions: [], error: '', filter: '' };
  },
  computed: {
    filteredEvents() {
      if (!this.filter) return this.events;
      const f = this.filter.toLowerCase();
      return this.events.filter(r => JSON.stringify(r).toLowerCase().includes(f));
    },
    filteredContentions() {
      if (!this.filter) return this.contentions;
      const f = this.filter.toLowerCase();
      return this.contentions.filter(r => JSON.stringify(r).toLowerCase().includes(f));
    },
  },
  template: `
    <section class="panel bridge-panel">
      <header class="panel-head">
        <h2>写闸争用</h2>
        <p class="hint">跨链桥铸赎守卫 · 写闸争用视图</p>
        <input class="filter" v-model="filter" placeholder="筛选关键字…" />
      </header>

      <details class="help-block">
        <summary>守卫台说明 · 写闸争用</summary>
        <p>行锁 acquire 已互斥：同一 resource_key 只许一路正式占，第二路整笔拒写并回滚，禁双成。</p>
        <p>争用审计分写：胜者落 lock.acquire，败者只落 lock.contended 痕，禁写 success。</p>
        <ul>
          <li>域：其它垂类行业 / web3 跨链桥资产铸赎</li>
          <li>写路径互斥：正式拒写 vs 影子升正（须择一）</li>
          <li>空桩：终局性预言机桥、合规筛查桥返回 501</li>
        </ul>
      </details>
      <p v-if="error" class="err">{{ error }}</p>

      <h3 class="section-title">当前正式占</h3>
      <table class="data-table" v-if="active.length">
        <thead><tr><th>资源键</th><th>正式占持有者</th></tr></thead>
        <tbody>
          <tr v-for="a in active" :key="a.resource_key">
            <td class="mono">{{ a.resource_key }}</td>
            <td><span class="badge">{{ a.holder }}</span></td>
          </tr>
        </tbody>
      </table>
      <p v-else class="hint">暂无正式占</p>

      <h3 class="section-title">争用痕（败者可稽）</h3>
      <table class="data-table" v-if="filteredContentions.length">
        <thead><tr><th>ID</th><th>败者</th><th>资源键</th><th>争用详情</th><th>时间</th></tr></thead>
        <tbody>
          <tr v-for="c in filteredContentions" :key="c.id">
            <td>{{ c.id }}</td>
            <td>{{ c.actor }}</td>
            <td class="mono">{{ c.target }}</td>
            <td>{{ c.detail }}</td>
            <td class="mono">{{ new Date(c.created_at * 1000).toLocaleString() }}</td>
          </tr>
        </tbody>
      </table>
      <p v-else class="hint">暂无争用痕</p>

      <h3 class="section-title">写闸事件账</h3>
      <table class="data-table" v-if="filteredEvents.length">
        <thead><tr><th>ID</th><th>单据号</th><th>资源键</th><th>持有者</th><th>动作</th><th>事由</th></tr></thead>
        <tbody>
          <tr v-for="r in filteredEvents" :key="r.id">
            <td>{{ r.id }}</td>
            <td class="mono">{{ r.code }}</td>
            <td class="mono">{{ r.resource_key }}</td>
            <td>{{ r.holder }}</td>
            <td><span class="badge">{{ r.action }}</span></td>
            <td>{{ r.reason || '—' }}</td>
          </tr>
        </tbody>
      </table>
      <p v-else class="hint">暂无记录</p>
    </section>
  `,
  async mounted() { await this.reload(); },
  watch: { refreshKey() { this.reload(); } },
  methods: {
    async reload() {
      try {
        const [active, events, contentions] = await Promise.all([
          BridgeAPI.locks_active(),
          BridgeAPI.list_locks(),
          BridgeAPI.list_contentions(),
        ]);
        this.active = active;
        this.events = events;
        this.contentions = contentions;
        this.error = '';
      } catch (e) { this.error = e.message; }
    },
  },
};
