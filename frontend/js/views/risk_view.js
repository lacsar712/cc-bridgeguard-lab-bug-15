const BGRiskView = {
  props: ["refreshKey"],
  data() {
    return { rows: [], error: '', filter: '' };
  },
  computed: {
    filtered() {
      if (!this.filter) return this.rows;
      const f = this.filter.toLowerCase();
      return this.rows.filter(r => JSON.stringify(r).toLowerCase().includes(f));
    },
  },
  template: `
    <section class="panel bridge-panel">
      <header class="panel-head">
        <h2>风险旗标</h2>
        <p class="hint">跨链桥铸赎守卫 · 风险旗标视图</p>
        <input class="filter" v-model="filter" placeholder="筛选关键字…" />
      </header>

      <details class="help-block">
        <summary>守卫台说明 · 风险旗标</summary>
        <p>高风险意图在此升旗跟踪；写闸争用被拒的账实漂移由总览口径灯如实呈报，不在此粉饰。</p>
        <p>影子草案路径仅供题面 H3 切口预留，不计入正式账口径。</p>
        <ul>
          <li>域：其它垂类行业 / web3 跨链桥资产铸赎</li>
          <li>写路径互斥：正式拒写 vs 影子升正（须择一）</li>
          <li>空桩：终局性预言机桥、合规筛查桥返回 501</li>
        </ul>
      </details>
      <p v-if="error" class="err">{{ error }}</p>

      <table class="data-table" v-if="filtered.length">
        <thead><tr><th>ID</th><th>旗标号</th><th>意图</th><th>级别</th><th>事由</th><th>状态</th><th>升旗时间</th></tr></thead>
        <tbody>
          <tr v-for="r in filtered" :key="r.id">
            <td>{{ r.id }}</td>
            <td class="mono">{{ r.flag_code }}</td>
            <td>{{ r.intent_id ?? '—' }}</td>
            <td><span class="badge">{{ r.level }}</span></td>
            <td>{{ r.reason }}</td>
            <td><span class="badge">{{ r.status }}</span></td>
            <td class="mono">{{ r.created_at ? new Date(r.created_at * 1000).toLocaleString() : '—' }}</td>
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
        this.rows = await BridgeAPI.list_risk();
        this.error = '';
      } catch (e) { this.error = e.message; }
    },
  },
};
