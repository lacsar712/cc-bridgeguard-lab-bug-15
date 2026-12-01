const BGWitnessesView = {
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
        <h2>见证封存</h2>
        <p class="hint">跨链桥铸赎守卫 · 见证封存视图</p>
        <input class="filter" v-model="filter" placeholder="筛选关键字…" />
      </header>

      <details class="help-block">
        <summary>守卫台说明 · 见证封存</summary>
        <p>正式铸造凭证须先封存有效见证；未封存则正式凭证与赎回册零增，写闸口径不旁路。</p>
        <p>影子草案路径仅供题面 H3 切口预留，不计入正式账口径。</p>
        <ul>
          <li>域：其它垂类行业 / web3 跨链桥资产铸赎</li>
          <li>写路径互斥：正式拒写 vs 影子升正（须择一）</li>
          <li>空桩：终局性预言机桥、合规筛查桥返回 501</li>
        </ul>
      </details>
      <p v-if="error" class="err">{{ error }}</p>

      <table class="data-table" v-if="filtered.length">
        <thead><tr><th>ID</th><th>见证号</th><th>意图</th><th>中继</th><th>状态</th><th>封存人</th><th>封存时间</th></tr></thead>
        <tbody>
          <tr v-for="r in filtered" :key="r.id">
            <td>{{ r.id }}</td>
            <td class="mono">{{ r.witness_code }}</td>
            <td>{{ r.intent_id }}</td>
            <td>{{ r.relayer_id ?? '—' }}</td>
            <td><span class="badge">{{ r.status }}</span></td>
            <td>{{ r.sealed_by || '—' }}</td>
            <td class="mono">{{ r.sealed_at ? new Date(r.sealed_at * 1000).toLocaleString() : '—' }}</td>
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
        this.rows = await BridgeAPI.list_witnesses();
        this.error = '';
      } catch (e) { this.error = e.message; }
    },
  },
};
