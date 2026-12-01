const BGIntentsView = {
  props: ["refreshKey"],
  data() {
    return { rows: [], gates: {}, error: '', filter: '' };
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
        <h2>锁定意图</h2>
        <p class="hint">跨链桥铸赎守卫 · 锁定意图视图</p>
        <input class="filter" v-model="filter" placeholder="筛选关键字…" />
      </header>

      <details class="help-block">
        <summary>守卫台说明 · 锁定意图</summary>
        <p>原链锁定须先占该意图写闸：非持有者锁意图整笔拒写并回滚，败者不得落意图。</p>
        <p>影子草案路径仅供题面 H3 切口预留，不计入正式账口径。</p>
        <ul>
          <li>域：其它垂类行业 / web3 跨链桥资产铸赎</li>
          <li>写路径互斥：正式拒写 vs 影子升正（须择一）</li>
          <li>空桩：终局性预言机桥、合规筛查桥返回 501</li>
        </ul>
      </details>
      <p v-if="error" class="err">{{ error }}</p>

      <table class="data-table" v-if="filtered.length">
        <thead><tr><th>ID</th><th>意图号</th><th>桥</th><th>资产</th><th>数量(wei)</th><th>状态</th><th>写闸持有者</th></tr></thead>
        <tbody>
          <tr v-for="r in filtered" :key="r.id">
            <td>{{ r.id }}</td>
            <td class="mono">{{ r.intent_code }}</td>
            <td>{{ r.bridge_title }}</td>
            <td>{{ r.asset_symbol }}</td>
            <td class="mono">{{ r.amount_wei }}</td>
            <td><span class="badge">{{ r.status }}</span></td>
            <td>{{ gates['intent:' + r.id] || '—' }}</td>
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
        const [rows, active] = await Promise.all([
          BridgeAPI.list_intents(),
          BridgeAPI.locks_active(),
        ]);
        this.rows = rows;
        this.gates = Object.fromEntries(active.map(a => [a.resource_key, a.holder]));
        this.error = '';
      } catch (e) { this.error = e.message; }
    },
  },
};
