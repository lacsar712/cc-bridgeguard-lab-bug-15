const BGDashboardView = {
  props: ["refreshKey"],
  data() {
    return { summary: null, error: "", filter: "" };
  },
  computed: {
    lamp() {
      const s = this.summary || {};
      return (window.BG_PAINT_15 ? BG_PAINT_15.apply(s).paint_chip : s.paint_chip) || null;
    },
    lampClass() {
      if (!this.lamp) return "";
      return window.BG_PAINT_15 ? BG_PAINT_15.chipClass(this.lamp.aligned) : "";
    },
    lampText() {
      return window.BG_PAINT_15 ? BG_PAINT_15.chipText(this.lamp) : (this.lamp && this.lamp.chip) || "—";
    },
    driftKeys() {
      return (this.lamp && this.lamp.drift) || [];
    },
    contentions() {
      const c = this.lamp && this.lamp.contention;
      return c ? c.contentions : 0;
    },
    cards() {
      const s = this.summary || {};
      return [
        { label: "公链", value: s.chains ?? "—" },
        { label: "跨链桥", value: s.bridges ?? "—" },
        { label: "锁定意图", value: s.lock_intents ?? "—" },
        { label: "封存见证", value: s.sealed_witnesses ?? "—" },
        { label: "正式凭证", value: s.official_vouchers ?? "—" },
        { label: "赎回入账", value: s.posted_redeems ?? "—" },
        { label: "争用被拒痕", value: this.contentions },
      ];
    },
  },
  template: `
    <section class="panel bridge-panel">
      <header class="panel-head">
        <h2>运行总览</h2>
        <p class="hint">观测公链、桥路由、见证封存与铸造/赎回口径是否同账</p>
      </header>

      <details class="help-block">
        <summary>守卫口径说明</summary>
        <p>正式铸造凭证须先封存见证；赎回册回写须已开挑战期锁；原链释放在挑战满期且赎回册入账后方可执行。</p>
        <p>行锁 acquire 已互斥：同一写闸只许一路正式占，争用被拒分写 lock.contended 痕，败者不得落意图。</p>
        <ul>
          <li>域：其它垂类行业 / web3 跨链桥资产铸赎</li>
          <li>写路径互斥：正式拒写 vs 影子升正（须择一）</li>
          <li>空桩：终局性预言机桥、合规筛查桥返回 501</li>
        </ul>
      </details>

      <p v-if="error" class="err">{{ error }}</p>

      <div class="stat-grid">
        <div class="stat" v-for="c in cards" :key="c.label">
          <span>{{ c.label }}</span>
          <b>{{ c.value }}</b>
        </div>
        <div class="stat" v-if="lamp">
          <span>{{ (summary && summary.paint_title) || "口径灯" }}</span>
          <b :class="lampClass">{{ lampText }}</b>
        </div>
      </div>
      <ul v-if="driftKeys.length" class="drift-list">
        <li v-for="k in driftKeys" :key="k">账实漂移：{{ k }} 出现多路成功 acquire，口径未齐</li>
      </ul>
    </section>
  `,
  async mounted() {
    await this.load();
  },
  watch: {
    refreshKey() {
      this.load();
    },
  },
  methods: {
    async load() {
      try {
        this.summary = await BridgeAPI.dashboard();
        this.error = "";
      } catch (e) {
        this.error = e.message;
      }
    },
  },
};
