(() => {
  "use strict";

  const OPTION_LABELS_BN = { a: "ক", b: "খ", c: "গ", d: "ঘ" };
  const BN_DIGITS = ["০", "১", "২", "৩", "৪", "৫", "৬", "৭", "৮", "৯"];

  const toBnNumber = (val) =>
    String(val).replace(/\d/g, (d) => BN_DIGITS[Number(d)]);

  const chapterLabel = (ch) =>
    ch.chapter_no >= 90 ? ch.chapter_title : `অধ্যায়-${toBnNumber(String(ch.chapter_no).padStart(2, "0"))}`;

  const formatTimer = (totalSeconds) => {
    const clamped = Math.max(0, Math.floor(totalSeconds));
    const hrs = Math.floor(clamped / 3600);
    const mins = Math.floor((clamped % 3600) / 60);
    const secs = clamped % 60;
    const pad = (n) => String(n).padStart(2, "0");
    return hrs > 0 ? `${pad(hrs)}:${pad(mins)}:${pad(secs)}` : `${pad(mins)}:${pad(secs)}`;
  };

  const formatDurationBn = (totalSeconds) => {
    const mins = Math.floor(totalSeconds / 60);
    const secs = totalSeconds % 60;
    if (mins === 0) return `${toBnNumber(secs)} সেকেন্ড`;
    if (secs === 0) return `${toBnNumber(mins)} মিনিট`;
    return `${toBnNumber(mins)} মিনিট ${toBnNumber(secs)} সেকেন্ড`;
  };

  const escapeHtml = (str) =>
    String(str ?? "")
      .replace(/&/g, "&amp;")
      .replace(/</g, "&lt;")
      .replace(/>/g, "&gt;")
      .replace(/"/g, "&quot;")
      .replace(/'/g, "&#39;");

  const state = {
    config: {
      seconds_per_question: 30,
      right_answer_mark: 1.0,
      negative_mark: 0.25,
    },
    catalog: null,
    currentView: "home",
    selectedSubject: null,
    selectedChapterSummary: null,
    setupOptions: {
      limit: null, // null = All
      shuffle: false,
      examOnly: false,
      author: null, // null = All writers
    },
    session: {
      mode: null, // "practice" | "test"
      chapter: null,
      questions: [],
      answers: {}, // { questionId: "a" | "b" | "c" | "d" }
      timerId: null,
      totalSeconds: 0,
      remainingSeconds: 0,
      startedAt: null,
      submitted: false,
      result: null,
      reviewFilter: "all",
    },
  };

  const els = {
    breadcrumbList: document.getElementById("breadcrumb-list"),
    cfgTimeChip: document.getElementById("cfg-time-chip"),
    cfgRightChip: document.getElementById("cfg-right-chip"),
    cfgNegChip: document.getElementById("cfg-neg-chip"),

    views: {
      home: document.getElementById("view-home"),
      subject: document.getElementById("view-subject"),
      setup: document.getElementById("view-chapter-setup"),
      practice: document.getElementById("view-practice"),
      test: document.getElementById("view-test"),
      result: document.getElementById("view-result"),
    },

    // Home
    statSubjects: document.getElementById("stat-subjects"),
    statChapters: document.getElementById("stat-chapters"),
    statQuestions: document.getElementById("stat-questions"),
    subjectGrid: document.getElementById("subject-grid"),

    // Subject
    subjectBanner: document.getElementById("subject-banner"),
    subjectCodeTag: document.getElementById("subject-code-tag"),
    subjectHeading: document.getElementById("subject-heading"),
    subjectSub: document.getElementById("subject-sub"),
    subjectBannerCounts: document.getElementById("subject-banner-counts"),
    chaptersContainer: document.getElementById("chapters-container"),

    // Setup
    setupBadges: document.getElementById("setup-badges"),
    setupHeading: document.getElementById("setup-heading"),
    setupMeta: document.getElementById("setup-meta"),
    authorFilterGroup: document.getElementById("author-filter-group"),
    authorFilterChips: document.getElementById("author-filter-chips"),
    limitChips: document.getElementById("question-limit-chips"),
    optShuffle: document.getElementById("opt-shuffle"),
    optExamOnly: document.getElementById("opt-exam-only"),
    optExamOnlyLabel: document.getElementById("opt-exam-only-label"),
    setupSecPerQ: document.getElementById("setup-sec-per-q"),
    setupRightMark: document.getElementById("setup-right-mark"),
    setupNegMark: document.getElementById("setup-neg-mark"),
    estimatedTimeBox: document.getElementById("estimated-time-box"),

    // Practice
    practiceKicker: document.getElementById("practice-kicker"),
    practiceHeading: document.getElementById("practice-heading"),
    practiceQuestionList: document.getElementById("practice-question-list"),
    prProgress: document.getElementById("pr-progress"),
    prRight: document.getElementById("pr-right"),
    prWrong: document.getElementById("pr-wrong"),

    // Test + Sticky Bar
    examStickyBar: document.getElementById("exam-sticky-bar"),
    examBarTitle: document.getElementById("exam-bar-title"),
    examTimerPill: document.getElementById("exam-timer-pill"),
    examTimerReadout: document.getElementById("exam-timer-readout"),
    examAnsweredReadout: document.getElementById("exam-answered-readout"),
    examProgressFill: document.getElementById("exam-progress-fill"),
    testKicker: document.getElementById("test-kicker"),
    testHeading: document.getElementById("test-heading"),
    testQuestionList: document.getElementById("test-question-list"),

    // Dialog
    confirmDialog: document.getElementById("submit-confirm-dialog"),
    confirmDialogSummary: document.getElementById("confirm-dialog-summary"),
    dlgTotal: document.getElementById("dlg-total"),
    dlgAnswered: document.getElementById("dlg-answered"),
    dlgUnanswered: document.getElementById("dlg-unanswered"),
    dlgWarning: document.getElementById("dlg-warning"),

    // Result
    resultChapterLabel: document.getElementById("result-chapter-label"),
    resNetScore: document.getElementById("res-net-score"),
    resTotalMarks: document.getElementById("res-total-marks"),
    resMetaLine: document.getElementById("res-meta-line"),
    resTotalQ: document.getElementById("res-total-q"),
    resMaxMarks: document.getElementById("res-max-marks"),
    resAnswered: document.getElementById("res-answered"),
    resUnanswered: document.getElementById("res-unanswered"),
    resRightCount: document.getElementById("res-right-count"),
    resWrongCount: document.getElementById("res-wrong-count"),
    resRightMarks: document.getElementById("res-right-marks"),
    resNegMarks: document.getElementById("res-neg-marks"),
    fltAll: document.getElementById("flt-all"),
    fltRight: document.getElementById("flt-right"),
    fltWrong: document.getElementById("flt-wrong"),
    fltUnanswered: document.getElementById("flt-unanswered"),
    reviewFilterBar: document.getElementById("review-filter-bar"),
    reviewQuestionList: document.getElementById("review-question-list"),
  };

  function stopTimer() {
    if (state.session.timerId !== null) {
      clearInterval(state.session.timerId);
      state.session.timerId = null;
    }
  }

  function switchView(viewName) {
    if (viewName !== "test") {
      stopTimer();
      els.examStickyBar.hidden = true;
    } else {
      els.examStickyBar.hidden = false;
    }

    state.currentView = viewName;
    for (const [key, node] of Object.entries(els.views)) {
      node.hidden = key !== viewName;
    }
    renderBreadcrumbs();
    window.scrollTo({ top: 0, behavior: "instant" });
  }

  function renderBreadcrumbs() {
    const items = [];
    items.push({
      label: "বিষয়সমূহ",
      action: state.currentView === "home" ? null : () => switchView("home"),
    });

    if (state.selectedSubject && state.currentView !== "home") {
      items.push({
        label: state.selectedSubject.name_bn,
        action:
          state.currentView === "subject"
            ? null
            : () => openSubject(state.selectedSubject.id),
      });
    }

    if (
      state.selectedChapterSummary &&
      ["setup", "practice", "test", "result"].includes(state.currentView)
    ) {
      items.push({
        label: `${chapterLabel(state.selectedChapterSummary)}${state.selectedChapterSummary.chapter_no >= 90 ? "" : `: ${state.selectedChapterSummary.chapter_title}`}`,
        action:
          state.currentView === "setup"
            ? null
            : () => openChapterSetup(state.selectedChapterSummary),
      });
    }

    const modeLabels = {
      practice: "প্র্যাকটিস মোড",
      test: "টেস্ট মোড",
      result: "ফলাফল ও রিভিউ",
    };
    if (modeLabels[state.currentView]) {
      items.push({ label: modeLabels[state.currentView], action: null });
    }

    els.breadcrumbList.innerHTML = "";
    items.forEach((item) => {
      const li = document.createElement("li");
      if (item.action) {
        const btn = document.createElement("button");
        btn.type = "button";
        btn.className = "breadcrumb-link";
        btn.textContent = item.label;
        btn.addEventListener("click", item.action);
        li.appendChild(btn);
      } else {
        const span = document.createElement("span");
        span.className = "breadcrumb-current";
        span.textContent = item.label;
        li.appendChild(span);
      }
      els.breadcrumbList.appendChild(li);
    });
  }

  async function initApp() {
    try {
      const [cfgRes, catRes] = await Promise.all([
        fetch("/api/config"),
        fetch("/api/catalog"),
      ]);
      state.config = await cfgRes.json();
      state.catalog = await catRes.json();

      applyConfigBadges();
      renderHome();
      switchView("home");
    } catch (err) {
      els.subjectGrid.innerHTML = `<div class="empty-state"><h2>সার্ভারের সাথে সংযোগ ব্যর্থ হয়েছে</h2><p>${escapeHtml(err.message)}</p></div>`;
    }
  }

  function applyConfigBadges() {
    const { seconds_per_question, right_answer_mark, negative_mark } = state.config;
    els.cfgTimeChip.textContent = `${toBnNumber(seconds_per_question)} সে./প্রশ্ন`;
    els.cfgRightChip.textContent = `+${right_answer_mark.toFixed(2)}`;
    els.cfgNegChip.textContent = `−${negative_mark.toFixed(2)}`;
  }

  /* ========================================================================
     VIEW 1: HOME (SUBJECTS)
     ======================================================================== */
  function renderHome() {
    const cat = state.catalog;
    els.statSubjects.textContent = toBnNumber(cat.subjects.length);
    els.statChapters.textContent = toBnNumber(cat.total_chapters);
    els.statQuestions.textContent = toBnNumber(cat.total_questions);

    els.subjectGrid.innerHTML = "";
    cat.subjects.forEach((subj) => {
      const card = document.createElement("button");
      card.type = "button";
      card.className = "subject-card";
      card.style.setProperty("--subj-accent", subj.accent);

      const hasData = subj.chapters.length > 0;
      card.innerHTML = `
        <div class="subject-card-head">
          <span class="subject-code-tag">${escapeHtml(subj.code)}</span>
          <span class="subject-status-pill ${hasData ? "" : "is-empty"}">
            ${hasData ? `${toBnNumber(subj.chapters.length)}টি অধ্যায় প্রস্তুত` : "PDF অপেক্ষমাণ"}
          </span>
        </div>
        <div>
          <h3>${escapeHtml(subj.name_bn)}</h3>
          <div class="subject-card-en">${escapeHtml(subj.name_en)}</div>
        </div>
        <div class="subject-card-foot">
          <span>মোট প্রশ্ন: <strong>${toBnNumber(subj.total_questions)}</strong></span>
          <span class="subject-arrow" aria-hidden="true">প্রবেশ করুন →</span>
        </div>
      `;

      card.addEventListener("click", () => openSubject(subj.id));
      els.subjectGrid.appendChild(card);
    });
  }

  /* ========================================================================
     VIEW 2: SUBJECT CHAPTERS
     ======================================================================== */
  function openSubject(subjectId) {
    const subj = state.catalog.subjects.find((s) => s.id === subjectId);
    if (!subj) return;

    state.selectedSubject = subj;
    state.selectedChapterSummary = null;

    els.subjectBanner.style.setProperty("--subj-accent", subj.accent);
    els.subjectCodeTag.textContent = subj.code;
    els.subjectHeading.textContent = subj.name_bn;
    els.subjectSub.textContent = `${subj.name_en} — অধ্যায়ভিত্তিক প্রশ্নব্যাংক ও মডেল টেস্ট`;

    els.subjectBannerCounts.innerHTML = `
      <span class="pill-stat pill-neutral">অধ্যায়: ${toBnNumber(subj.chapters.length)}</span>
      <span class="pill-stat pill-right">মোট প্রশ্ন: ${toBnNumber(subj.total_questions)}</span>
    `;

    els.chaptersContainer.innerHTML = "";
    if (subj.chapters.length === 0) {
      els.chaptersContainer.innerHTML = `
        <div class="empty-state">
          <h2>${escapeHtml(subj.name_bn)} বিষয়ের প্রশ্ন এখনো যুক্ত হয়নি</h2>
          <p>সোর্স PDF ফাইলটি <code>sources/</code> ফোল্ডারে রেখে কর্পাস পাইপলাইন চালালে অথবা <code>data/${escapeHtml(subj.id)}/</code> ফোল্ডারে JSON ফাইল রাখলেই অধ্যায়গুলো স্বয়ংক্রিয়ভাবে এখানে চলে আসবে।</p>
        </div>
      `;
    } else {
      const grouped = new Map();
      subj.chapters.forEach((ch) => {
        const key = ch.paper || subj.name_bn;
        if (!grouped.has(key)) grouped.set(key, []);
        grouped.get(key).push(ch);
      });

      for (const [paperName, list] of grouped.entries()) {
        const groupEl = document.createElement("div");
        groupEl.className = "paper-group";

        const titleEl = document.createElement("h2");
        titleEl.className = "paper-group-title";
        titleEl.textContent = paperName;
        groupEl.appendChild(titleEl);

        const grid = document.createElement("div");
        grid.className = "chapter-grid";

        list.forEach((ch) => {
          const btn = document.createElement("button");
          btn.type = "button";
          btn.className = "chapter-card";
          btn.innerHTML = `
            <div class="chapter-card-top">
              <span class="chapter-no-pill">${escapeHtml(chapterLabel(ch))}</span>
              ${ch.reference_book ? `<span class="ref-book-tag">রেফারেন্স: ${escapeHtml(ch.reference_book)}</span>` : ""}
            </div>
            <h3>${escapeHtml(ch.chapter_title)}</h3>
            <div class="chapter-meta-row">
              <span class="chapter-mini-chip">মোট ${toBnNumber(ch.question_count)}টি প্রশ্ন</span>
              <span class="chapter-mini-chip">সাধারণ ${toBnNumber(ch.single_count)}</span>
              <span class="chapter-mini-chip">বহুপদী ${toBnNumber(ch.multiple_completion_count)}</span>
              ${ch.exam_tagged_count > 0 ? `<span class="chapter-mini-chip">বিগত পরীক্ষা ${toBnNumber(ch.exam_tagged_count)}</span>` : ""}
            </div>
          `;
          btn.addEventListener("click", () => openChapterSetup(ch));
          grid.appendChild(btn);
        });

        groupEl.appendChild(grid);
        els.chaptersContainer.appendChild(groupEl);
      }
    }

    switchView("subject");
  }

  /* ========================================================================
     VIEW 3: CHAPTER SETUP
     ======================================================================== */
  function openChapterSetup(chapterSummary) {
    state.selectedChapterSummary = chapterSummary;
    state.setupOptions = { limit: null, shuffle: false, examOnly: false, author: null };

    els.setupBadges.innerHTML = `
      <span class="chapter-no-pill">${escapeHtml(chapterSummary.paper || state.selectedSubject.name_bn)}</span>
      <span class="chapter-no-pill">${escapeHtml(chapterLabel(chapterSummary))}</span>
      ${chapterSummary.reference_book ? `<span class="meta-chip">রেফারেন্স: ${escapeHtml(chapterSummary.reference_book)}</span>` : ""}
    `;
    els.setupHeading.textContent = chapterSummary.chapter_title;
    els.setupMeta.textContent = `মোট ${toBnNumber(chapterSummary.question_count)}টি প্রশ্ন (সাধারণ: ${toBnNumber(chapterSummary.single_count)}, বহুপদী সমাপ্তিসূচক: ${toBnNumber(chapterSummary.multiple_completion_count)})`;

    els.optShuffle.checked = false;
    els.optExamOnly.checked = false;
    els.optExamOnly.disabled = chapterSummary.exam_tagged_count === 0;
    els.optExamOnlyLabel.textContent =
      chapterSummary.exam_tagged_count > 0
        ? `শুধুমাত্র বিগত পরীক্ষার প্রশ্ন — MAT/DAT/BCS ইত্যাদি (${toBnNumber(chapterSummary.exam_tagged_count)}টি)`
        : "শুধুমাত্র বিগত পরীক্ষার প্রশ্ন (এই অধ্যায়ে নেই)";

    els.setupSecPerQ.textContent = `${toBnNumber(state.config.seconds_per_question)} সেকেন্ড`;
    els.setupRightMark.textContent = `+${state.config.right_answer_mark}`;
    els.setupNegMark.textContent = `−${state.config.negative_mark}`;

    renderAuthorFilterChips();
    renderLimitChips();
    updateEstimatedTime();
    switchView("setup");
  }

  function renderAuthorFilterChips() {
    const ch = state.selectedChapterSummary;
    const entries = ch && ch.author_counts ? Object.entries(ch.author_counts) : [];
    if (entries.length < 2) {
      els.authorFilterGroup.hidden = true;
      els.authorFilterChips.innerHTML = "";
      return;
    }
    els.authorFilterGroup.hidden = false;
    els.authorFilterChips.innerHTML = "";
    const options = [{ label: `সব লেখক (${toBnNumber(ch.question_count)}টি)`, value: null }];
    entries.forEach(([name, count]) => {
      options.push({ label: `${name} (${toBnNumber(count)}টি)`, value: name });
    });
    options.forEach((opt) => {
      const btn = document.createElement("button");
      btn.type = "button";
      btn.className = "limit-chip" + (state.setupOptions.author === opt.value ? " is-selected" : "");
      btn.textContent = opt.label;
      btn.addEventListener("click", () => {
        state.setupOptions.author = opt.value;
        renderAuthorFilterChips();
        renderLimitChips();
        updateEstimatedTime();
      });
      els.authorFilterChips.appendChild(btn);
    });
  }

  function getAvailableCountForSetup() {
    const ch = state.selectedChapterSummary;
    if (!ch) return 0;
    if (state.setupOptions.author && ch.author_counts && ch.author_counts[state.setupOptions.author]) {
      const authorTotal = ch.author_counts[state.setupOptions.author];
      return state.setupOptions.examOnly ? Math.min(authorTotal, ch.exam_tagged_count) : authorTotal;
    }
    return state.setupOptions.examOnly ? ch.exam_tagged_count : ch.question_count;
  }

  function renderLimitChips() {
    const avail = getAvailableCountForSetup();
    const presets = [10, 25, 50, 100].filter((n) => n < avail);
    const options = [{ label: `সব (${toBnNumber(avail)}টি)`, value: null }];
    presets.forEach((n) => options.push({ label: `${toBnNumber(n)}টি`, value: n }));

    if (state.setupOptions.limit !== null && state.setupOptions.limit >= avail) {
      state.setupOptions.limit = null;
    }

    els.limitChips.innerHTML = "";
    options.forEach((opt) => {
      const btn = document.createElement("button");
      btn.type = "button";
      btn.className = "limit-chip" + (state.setupOptions.limit === opt.value ? " is-selected" : "");
      btn.textContent = opt.label;
      btn.addEventListener("click", () => {
        state.setupOptions.limit = opt.value;
        renderLimitChips();
        updateEstimatedTime();
      });
      els.limitChips.appendChild(btn);
    });
  }

  function updateEstimatedTime() {
    const avail = getAvailableCountForSetup();
    const effectiveCount =
      state.setupOptions.limit === null ? avail : Math.min(state.setupOptions.limit, avail);
    const secs = effectiveCount * state.config.seconds_per_question;
    els.estimatedTimeBox.textContent = `মোট প্রশ্ন: ${toBnNumber(effectiveCount)}টি · সময়: ${formatDurationBn(secs)} (${formatTimer(secs)})`;
  }

  async function startSession(mode) {
    const subj = state.selectedSubject;
    const ch = state.selectedChapterSummary;
    if (!subj || !ch) return;

    const params = new URLSearchParams();
    if (state.setupOptions.limit !== null) params.set("limit", String(state.setupOptions.limit));
    if (state.setupOptions.shuffle) params.set("shuffle", "true");
    if (state.setupOptions.examOnly) params.set("exam_only", "true");
    if (state.setupOptions.author) params.set("author", state.setupOptions.author);

    const res = await fetch(
      `/api/subjects/${encodeURIComponent(subj.id)}/chapters/${encodeURIComponent(ch.chapter_id)}?${params.toString()}`
    );
    if (!res.ok) {
      alert("অধ্যায়ের প্রশ্ন লোড করা যায়নি।");
      return;
    }
    const data = await res.json();
    if (!data.questions || data.questions.length === 0) {
      alert("নির্বাচিত ফিল্টারে কোনো প্রশ্ন পাওয়া যায়নি।");
      return;
    }

    if (data.config) {
      state.config = data.config;
      applyConfigBadges();
    }

    state.session = {
      mode,
      chapter: data,
      questions: data.questions,
      answers: {},
      timerId: null,
      totalSeconds: data.questions.length * state.config.seconds_per_question,
      remainingSeconds: data.questions.length * state.config.seconds_per_question,
      startedAt: Date.now(),
      submitted: false,
      result: null,
      reviewFilter: "all",
    };

    if (mode === "practice") {
      renderPracticeMode();
      switchView("practice");
    } else {
      renderTestMode();
      switchView("test");
      startTestTimer();
    }
  }

  /* ========================================================================
     SHARED QUESTION CARD HEADER / STATEMENTS BUILDER
     ======================================================================== */
  function buildQuestionHeaderHtml(q, index, verdictBadgeHtml = "") {
    const typeBadge =
      q.type === "multiple_completion"
        ? `<span class="q-type-badge">বহুপদী সমাপ্তিসূচক</span>`
        : "";
    const authorLabel = q.source && q.source.author ? q.source.author.split("(")[0].trim() : "";
    const authorBadge = authorLabel
      ? `<span class="author-tag">${escapeHtml(authorLabel)}</span>`
      : "";
    const examTagsHtml = (q.exam_tags || [])
      .map((tag) => `<span class="exam-tag">${escapeHtml(tag)}</span>`)
      .join("");

    let statementsHtml = "";
    if (q.type === "multiple_completion" && q.statements && q.statements.length > 0) {
      const items = q.statements.map((st) => `<li>${escapeHtml(st)}</li>`).join("");
      statementsHtml = `
        <ul class="statements-box">${items}</ul>
        <p class="q-footer-prompt">${escapeHtml(q.question_footer || "নিচের কোনটি সঠিক?")}</p>
      `;
    }

    return `
      <div class="q-meta-row">
        <div class="q-meta-left">
          <span class="q-num">প্রশ্ন ${toBnNumber(index + 1)}</span>
          ${typeBadge}
          ${authorBadge}
          ${examTagsHtml}
        </div>
        ${verdictBadgeHtml}
      </div>
      <p class="q-stem">${escapeHtml(q.question)}</p>
      ${statementsHtml}
    `;
  }

  function buildSolutionDetailsHtml(q, openByDefault = false) {
    const correctLabel = OPTION_LABELS_BN[q.answer] || q.answer;
    const correctText = q.options[q.answer];
    const sourceInfo = q.source
      ? `<p class="solution-source"><strong>মূল সূত্র (PDF):</strong> ${escapeHtml(q.source.raw_fact)} <span>(${escapeHtml(q.source.pdf)}, পৃষ্ঠা ${toBnNumber(q.source.page)}${q.source.section ? `, ${escapeHtml(q.source.section)}` : ""}, ক্রমিক ${escapeHtml(q.source.fact_no)})</span></p>`
      : "";
    const correctionInfo = q.source && q.source.correction
      ? `<p class="solution-correction"><strong>সংশোধনী:</strong> ${escapeHtml(q.source.correction)}</p>`
      : "";

    return `
      <details class="solution-details"${openByDefault ? " open" : ""}>
        <summary>সমাধান ও ব্যাখ্যা দেখুন</summary>
        <div class="solution-body">
          <p class="solution-answer-line">সঠিক উত্তর: (${escapeHtml(correctLabel)}) ${escapeHtml(correctText)}</p>
          <p class="solution-explanation">${escapeHtml(q.explanation)}</p>
          ${sourceInfo}
          ${correctionInfo}
        </div>
      </details>
    `;
  }

  /* ========================================================================
     VIEW 4: PRACTICE MODE
     ======================================================================== */
  function renderPracticeMode() {
    const ch = state.session.chapter;
    els.practiceKicker.textContent = `${ch.subject_name} · ${ch.paper || ""} · ${chapterLabel(ch)}`;
    els.practiceHeading.textContent = ch.chapter_title;

    els.practiceQuestionList.innerHTML = "";
    state.session.questions.forEach((q, idx) => {
      const card = document.createElement("article");
      card.className = "question-card";
      card.dataset.qid = q.id;
      renderSinglePracticeCard(card, q, idx);
      els.practiceQuestionList.appendChild(card);
    });

    updatePracticeStats();
  }

  function renderSinglePracticeCard(card, q, idx) {
    const chosen = state.session.answers[q.id] || null;
    const isAnswered = chosen !== null;
    const isRight = isAnswered && chosen === q.answer;

    card.className = "question-card";
    if (isAnswered) {
      card.classList.add(isRight ? "state-right" : "state-wrong");
    }

    const verdictHtml = isAnswered
      ? isRight
        ? `<span class="verdict-badge verdict-right">✓ সঠিক উত্তর</span>`
        : `<span class="verdict-badge verdict-wrong">✕ ভুল উত্তর</span>`
      : "";

    card.innerHTML = `
      ${buildQuestionHeaderHtml(q, idx, verdictHtml)}
      <div class="options-grid"></div>
      <div class="solution-slot"></div>
    `;

    const grid = card.querySelector(".options-grid");
    ["a", "b", "c", "d"].forEach((key) => {
      const btn = document.createElement("button");
      btn.type = "button";
      btn.className = "option-btn";
      btn.disabled = isAnswered;

      let marker = "";
      if (isAnswered) {
        if (key === q.answer) {
          btn.classList.add("is-correct");
          marker = "✓ সঠিক";
        } else if (key === chosen) {
          btn.classList.add("is-wrong");
          marker = "✕ আপনার উত্তর";
        }
      }

      btn.innerHTML = `
        <span class="omr-bubble">${OPTION_LABELS_BN[key]}</span>
        <span class="option-text">${escapeHtml(q.options[key])}</span>
        ${marker ? `<span class="option-marker">${marker}</span>` : ""}
      `;

      if (!isAnswered) {
        btn.addEventListener("click", () => {
          state.session.answers[q.id] = key;
          renderSinglePracticeCard(card, q, idx);
          updatePracticeStats();
        });
      }

      grid.appendChild(btn);
    });

    const solSlot = card.querySelector(".solution-slot");
    if (!isAnswered) {
      solSlot.innerHTML = `<div class="solution-locked-note">সমাধান দেখার জন্য প্রথমে একটি অপশন নির্বাচন করুন।</div>`;
    } else {
      // Solution is attached collapsed by default in Practice Mode (can be expanded with one click,
      // or we keep it collapsed as requested: "the solution will be in with the questions (as collapsed),
      // first student will select an option then can see it is right or wrong with the solution")
      solSlot.innerHTML = buildSolutionDetailsHtml(q, true);
    }
  }

  function updatePracticeStats() {
    const total = state.session.questions.length;
    let answered = 0;
    let right = 0;
    let wrong = 0;

    state.session.questions.forEach((q) => {
      const ans = state.session.answers[q.id];
      if (ans) {
        answered += 1;
        if (ans === q.answer) right += 1;
        else wrong += 1;
      }
    });

    els.prProgress.textContent = `সমাধান: ${toBnNumber(answered)} / ${toBnNumber(total)}`;
    els.prRight.textContent = `সঠিক: ${toBnNumber(right)}`;
    els.prWrong.textContent = `ভুল: ${toBnNumber(wrong)}`;
  }

  /* ========================================================================
     VIEW 5: TEST MODE
     ======================================================================== */
  function renderTestMode() {
    const ch = state.session.chapter;
    els.examBarTitle.textContent = `${ch.subject_name} · ${chapterLabel(ch)}${ch.chapter_no >= 90 ? "" : `: ${ch.chapter_title}`}`;
    els.testKicker.textContent = `${ch.subject_name} · ${ch.paper || ""} · ${chapterLabel(ch)}`;
    els.testHeading.textContent = `${ch.chapter_title} — মডেল টেস্ট`;

    els.testQuestionList.innerHTML = "";
    state.session.questions.forEach((q, idx) => {
      const card = document.createElement("article");
      card.className = "question-card";
      card.dataset.qid = q.id;
      card.innerHTML = `
        ${buildQuestionHeaderHtml(q, idx)}
        <div class="options-grid"></div>
      `;

      const grid = card.querySelector(".options-grid");
      ["a", "b", "c", "d"].forEach((key) => {
        const btn = document.createElement("button");
        btn.type = "button";
        btn.className = "option-btn";
        btn.dataset.optKey = key;
        btn.setAttribute("aria-pressed", "false");
        btn.innerHTML = `
          <span class="omr-bubble">${OPTION_LABELS_BN[key]}</span>
          <span class="option-text">${escapeHtml(q.options[key])}</span>
        `;

        btn.addEventListener("click", () => {
          const prev = state.session.answers[q.id];
          if (prev === key) {
            delete state.session.answers[q.id];
          } else {
            state.session.answers[q.id] = key;
          }
          syncTestCardSelection(card, q.id);
          updateTestProgressUI();
        });

        grid.appendChild(btn);
      });

      els.testQuestionList.appendChild(card);
    });

    updateTestProgressUI();
    updateTimerDisplay();
  }

  function syncTestCardSelection(card, qid) {
    const chosen = state.session.answers[qid] || null;
    card.querySelectorAll(".option-btn").forEach((btn) => {
      const isSelected = btn.dataset.optKey === chosen;
      btn.classList.toggle("is-selected", isSelected);
      btn.setAttribute("aria-pressed", String(isSelected));
    });
  }

  function updateTestProgressUI() {
    const total = state.session.questions.length;
    const answered = Object.keys(state.session.answers).length;
    els.examAnsweredReadout.textContent = `উত্তর: ${toBnNumber(answered)} / ${toBnNumber(total)}`;
    const pct = total > 0 ? (answered / total) * 100 : 0;
    els.examProgressFill.style.width = `${pct}%`;
  }

  function updateTimerDisplay() {
    const rem = state.session.remainingSeconds;
    const tot = state.session.totalSeconds;
    els.examTimerReadout.textContent = formatTimer(rem);

    const ratio = tot > 0 ? rem / tot : 0;
    els.examTimerPill.classList.toggle("is-critical", ratio <= 0.1 || rem <= 15);
    els.examTimerPill.classList.toggle("is-warning", ratio > 0.1 && ratio <= 0.25);
  }

  function startTestTimer() {
    stopTimer();
    updateTimerDisplay();
    state.session.timerId = setInterval(() => {
      state.session.remainingSeconds -= 1;
      updateTimerDisplay();
      if (state.session.remainingSeconds <= 0) {
        stopTimer();
        if (els.confirmDialog.open) {
          els.confirmDialog.close("timeout");
        }
        finalizeTest(true);
      }
    }, 1000);
  }

  function openSubmitConfirmation() {
    const total = state.session.questions.length;
    const answered = Object.keys(state.session.answers).length;
    const unanswered = total - answered;

    els.dlgTotal.textContent = toBnNumber(total);
    els.dlgAnswered.textContent = toBnNumber(answered);
    els.dlgUnanswered.textContent = toBnNumber(unanswered);
    els.confirmDialogSummary.textContent = `অবশিষ্ট সময়: ${formatTimer(state.session.remainingSeconds)}। সাবমিট করলে চূড়ান্ত ফলাফল ও উত্তর রিভিউ দেখতে পাবেন।`;
    els.dlgWarning.hidden = unanswered === 0;

    els.confirmDialog.showModal();
  }

  function finalizeTest(autoSubmitted = false) {
    if (state.session.submitted) return;
    stopTimer();
    state.session.submitted = true;

    const { right_answer_mark, negative_mark } = state.config;
    const totalQ = state.session.questions.length;
    let rightCount = 0;
    let wrongCount = 0;
    let unansweredCount = 0;

    const items = state.session.questions.map((q, idx) => {
      const chosen = state.session.answers[q.id] || null;
      let status = "unanswered";
      if (chosen === null) {
        unansweredCount += 1;
      } else if (chosen === q.answer) {
        status = "right";
        rightCount += 1;
      } else {
        status = "wrong";
        wrongCount += 1;
      }
      return { q, idx, chosen, status };
    });

    const answeredCount = rightCount + wrongCount;
    const totalMarks = totalQ * right_answer_mark;
    const rightMarks = rightCount * right_answer_mark;
    const negativeMarks = wrongCount * negative_mark;
    const netScore = rightMarks - negativeMarks;
    const timeTakenSeconds = Math.min(
      state.session.totalSeconds,
      Math.max(1, state.session.totalSeconds - Math.max(0, state.session.remainingSeconds))
    );

    state.session.result = {
      autoSubmitted,
      totalQ,
      totalMarks,
      answeredCount,
      unansweredCount,
      rightCount,
      wrongCount,
      rightMarks,
      negativeMarks,
      netScore,
      timeTakenSeconds,
      items,
    };
    state.session.reviewFilter = "all";

    renderResultView();
    switchView("result");
  }

  /* ========================================================================
     VIEW 6: TEST RESULT & FILTERED REVIEW
     ======================================================================== */
  function renderResultView() {
    const res = state.session.result;
    const ch = state.session.chapter;
    const pct = res.totalMarks > 0 ? ((res.netScore / res.totalMarks) * 100).toFixed(1) : "0.0";

    els.resultChapterLabel.textContent = `${ch.subject_name} · ${ch.paper || ""} · ${chapterLabel(ch)}${ch.chapter_no >= 90 ? "" : `: ${ch.chapter_title}`}`;
    els.resNetScore.textContent = res.netScore.toFixed(2);
    els.resTotalMarks.textContent = `/ ${res.totalMarks.toFixed(2)}`;
    els.resMetaLine.textContent =
      `শতকরা নম্বর: ${pct}% · ব্যয়িত সময়: ${formatDurationBn(res.timeTakenSeconds)}` +
      (res.autoSubmitted ? " · (সময় শেষ হওয়ায় স্বয়ংক্রিয়ভাবে সাবমিট হয়েছে)" : "");

    els.resTotalQ.textContent = toBnNumber(res.totalQ);
    els.resMaxMarks.textContent = res.totalMarks.toFixed(2);
    els.resAnswered.textContent = toBnNumber(res.answeredCount);
    els.resUnanswered.textContent = toBnNumber(res.unansweredCount);
    els.resRightCount.textContent = toBnNumber(res.rightCount);
    els.resWrongCount.textContent = toBnNumber(res.wrongCount);
    els.resRightMarks.textContent = `+${res.rightMarks.toFixed(2)}`;
    els.resNegMarks.textContent = `−${res.negativeMarks.toFixed(2)}`;

    els.fltAll.textContent = toBnNumber(res.totalQ);
    els.fltRight.textContent = toBnNumber(res.rightCount);
    els.fltWrong.textContent = toBnNumber(res.wrongCount);
    els.fltUnanswered.textContent = toBnNumber(res.unansweredCount);

    syncReviewFilterButtons();
    renderReviewList();
  }

  function syncReviewFilterButtons() {
    els.reviewFilterBar.querySelectorAll(".filter-btn").forEach((btn) => {
      const active = btn.dataset.filter === state.session.reviewFilter;
      btn.classList.toggle("is-active", active);
      btn.setAttribute("aria-pressed", String(active));
    });
  }

  function renderReviewList() {
    const res = state.session.result;
    if (!res) return;

    const filter = state.session.reviewFilter;
    const filtered =
      filter === "all" ? res.items : res.items.filter((item) => item.status === filter);

    els.reviewQuestionList.innerHTML = "";
    if (filtered.length === 0) {
      els.reviewQuestionList.innerHTML = `
        <div class="empty-state">
          <h2>এই ফিল্টারে কোনো প্রশ্ন নেই</h2>
          <p>অন্য একটি ফিল্টার নির্বাচন করে উত্তরগুলো দেখুন।</p>
        </div>
      `;
      return;
    }

    filtered.forEach(({ q, idx, chosen, status }) => {
      const card = document.createElement("article");
      card.className = `question-card state-${status}`;

      const badgeMap = {
        right: `<span class="verdict-badge verdict-right">✓ সঠিক (+${state.config.right_answer_mark})</span>`,
        wrong: `<span class="verdict-badge verdict-wrong">✕ ভুল (−${state.config.negative_mark})</span>`,
        unanswered: `<span class="verdict-badge verdict-unanswered">− উত্তরবিহীন (0)</span>`,
      };

      card.innerHTML = `
        ${buildQuestionHeaderHtml(q, idx, badgeMap[status])}
        <div class="options-grid"></div>
        ${buildSolutionDetailsHtml(q, status === "wrong")}
      `;

      const grid = card.querySelector(".options-grid");
      ["a", "b", "c", "d"].forEach((key) => {
        const opt = document.createElement("div");
        opt.className = "option-btn";

        let marker = "";
        if (key === q.answer && key === chosen) {
          opt.classList.add("is-correct");
          marker = "✓ আপনার সঠিক উত্তর";
        } else if (key === q.answer) {
          opt.classList.add("is-correct");
          marker = "✓ সঠিক উত্তর";
        } else if (key === chosen) {
          opt.classList.add("is-wrong");
          marker = "✕ আপনার উত্তর";
        }

        opt.innerHTML = `
          <span class="omr-bubble">${OPTION_LABELS_BN[key]}</span>
          <span class="option-text">${escapeHtml(q.options[key])}</span>
          ${marker ? `<span class="option-marker">${marker}</span>` : ""}
        `;
        grid.appendChild(opt);
      });

      els.reviewQuestionList.appendChild(card);
    });
  }

  /* ========================================================================
     EVENT LISTENERS
     ======================================================================== */
  document.getElementById("brand-home-btn").addEventListener("click", () => {
    switchView("home");
  });

  document.getElementById("back-to-home-btn").addEventListener("click", () => {
    switchView("home");
  });

  document.getElementById("back-to-subject-btn").addEventListener("click", () => {
    if (state.selectedSubject) openSubject(state.selectedSubject.id);
    else switchView("home");
  });

  els.optShuffle.addEventListener("change", () => {
    state.setupOptions.shuffle = els.optShuffle.checked;
  });

  els.optExamOnly.addEventListener("change", () => {
    state.setupOptions.examOnly = els.optExamOnly.checked;
    renderLimitChips();
    updateEstimatedTime();
  });

  document.getElementById("start-practice-btn").addEventListener("click", () => {
    startSession("practice");
  });

  document.getElementById("start-test-btn").addEventListener("click", () => {
    startSession("test");
  });

  document.getElementById("practice-back-btn").addEventListener("click", () => {
    openChapterSetup(state.selectedChapterSummary);
  });

  document.getElementById("practice-reset-btn").addEventListener("click", () => {
    state.session.answers = {};
    renderPracticeMode();
  });

  document.getElementById("open-submit-modal-btn").addEventListener("click", openSubmitConfirmation);
  document.getElementById("bottom-submit-modal-btn").addEventListener("click", openSubmitConfirmation);

  // Native <dialog> close handling (always reset returnValue per Modern Web Guidance)
  els.confirmDialog.addEventListener("close", () => {
    const choice = els.confirmDialog.returnValue;
    els.confirmDialog.returnValue = "";
    if (choice === "confirm") {
      finalizeTest(false);
    }
  });

  document.getElementById("result-back-chapter-btn").addEventListener("click", () => {
    openChapterSetup(state.selectedChapterSummary);
  });

  document.getElementById("result-retake-btn").addEventListener("click", () => {
    startSession("test");
  });

  document.getElementById("result-practice-btn").addEventListener("click", () => {
    startSession("practice");
  });

  els.reviewFilterBar.addEventListener("click", (e) => {
    const btn = e.target.closest(".filter-btn");
    if (!btn) return;
    state.session.reviewFilter = btn.dataset.filter;
    syncReviewFilterButtons();
    renderReviewList();
  });

  initApp();
})();
