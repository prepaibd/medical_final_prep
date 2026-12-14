(() => {
  "use strict";

  const OPTION_LABELS_BN = { a: "ক", b: "খ", c: "গ", d: "ঘ" };
  const BN_DIGITS = ["০", "১", "২", "৩", "৪", "৫", "৬", "৭", "৮", "৯"];

  const toBnNumber = (val) =>
    String(val).replace(/\d/g, (d) => BN_DIGITS[Number(d)]);

  const chapterLabel = (ch) => {
    const rr = /_rapid_review_(\d+)$/.exec(ch.chapter_id || "");
    if (rr) return `Rapid Review-${toBnNumber(rr[1].padStart(2, "0"))}`;
    return ch.chapter_no >= 90 ? ch.chapter_title : `অধ্যায়-${toBnNumber(String(ch.chapter_no).padStart(2, "0"))}`;
  };
  // Label plus title, without repeating the title when the label already is the title.
  const chapterFullLabel = (ch) => {
    const label = chapterLabel(ch);
    return label === ch.chapter_title ? label : `${label}: ${ch.chapter_title}`;
  };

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

  const STORAGE_KEYS = {
    wrong: "mfp_wrong_questions_v1",
    saved: "mfp_saved_questions_v1",
  };

  function loadStorageMap(key) {
    try {
      const raw = localStorage.getItem(key);
      if (!raw) return {};
      const parsed = JSON.parse(raw);
      return parsed && typeof parsed === "object" && !Array.isArray(parsed) ? parsed : {};
    } catch {
      return {};
    }
  }

  function saveStorageMap(key, map) {
    try {
      localStorage.setItem(key, JSON.stringify(map));
    } catch {
      // Ignore storage quota or private-mode errors
    }
  }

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
      examType: null, // null = any exam; "BCS" / "MAT" / "DAT" / "অন্যান্য"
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
    collections: {
      wrong: loadStorageMap(STORAGE_KEYS.wrong),
      saved: loadStorageMap(STORAGE_KEYS.saved),
    },
    collectionView: {
      kind: "wrong", // "wrong" | "saved"
      subjectFilter: "all",
      mode: "practice", // "practice" | "study"
      shuffleOrder: false,
      shuffledIds: null,
      practiceAnswers: {},
    },
  };

  const els = {
    siteHeader: document.getElementById("site-header"),
    breadcrumbStrip: document.getElementById("breadcrumb-strip"),
    breadcrumbList: document.getElementById("breadcrumb-list"),
    navHomeBtn: document.getElementById("nav-home-btn"),
    navWrongBtn: document.getElementById("nav-wrong-btn"),
    navSavedBtn: document.getElementById("nav-saved-btn"),
    navWrongCount: document.getElementById("nav-wrong-count"),
    navSavedCount: document.getElementById("nav-saved-count"),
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
      expertReview: document.getElementById("view-expert-review"),
      collection: document.getElementById("view-collection"),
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
    examTypeChips: document.getElementById("exam-type-chips"),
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
    resultWrongPracticeBtn: document.getElementById("result-wrong-practice-btn"),

    // Wrong / Saved Collection View
    colBanner: document.getElementById("col-banner"),
    colTag: document.getElementById("col-tag"),
    colHeading: document.getElementById("collection-heading"),
    colSub: document.getElementById("col-sub"),
    colBannerCounts: document.getElementById("col-banner-counts"),
    colSubjectChips: document.getElementById("col-subject-chips"),
    colModePracticeBtn: document.getElementById("col-mode-practice-btn"),
    colModeStudyBtn: document.getElementById("col-mode-study-btn"),
    colPracticeStats: document.getElementById("col-practice-stats"),
    colPrProgress: document.getElementById("col-pr-progress"),
    colPrRight: document.getElementById("col-pr-right"),
    colPrWrong: document.getElementById("col-pr-wrong"),
    colShuffleBtn: document.getElementById("col-shuffle-btn"),
    colResetBtn: document.getElementById("col-reset-btn"),
    colQuestionList: document.getElementById("col-question-list"),
    colClearBtn: document.getElementById("col-clear-btn"),
    colExportBtn: document.getElementById("col-export-btn"),
    colImportBtn: document.getElementById("col-import-btn"),
    colImportInput: document.getElementById("col-import-input"),
  };

  function syncHeaderHeight() {
    if (!els.siteHeader) return;
    const h = Math.ceil(els.siteHeader.getBoundingClientRect().height);
    document.documentElement.style.setProperty("--site-header-height", `${h}px`);
  }

  function updateHeaderCollectionCounts() {
    const wrongTotal = Object.keys(state.collections.wrong).length;
    const savedTotal = Object.keys(state.collections.saved).length;
    els.navWrongCount.textContent = toBnNumber(wrongTotal);
    els.navSavedCount.textContent = toBnNumber(savedTotal);
  }

  function buildQuestionContext(chapterCtx) {
    const subj = chapterCtx || state.selectedSubject || {};
    const chSum = state.selectedChapterSummary || {};
    return {
      subject_id: subj.subject_id || (state.selectedSubject && state.selectedSubject.id) || "",
      subject_name: subj.subject_name || (state.selectedSubject && state.selectedSubject.name_bn) || "",
      paper: subj.paper || chSum.paper || "",
      chapter_id: subj.chapter_id || chSum.chapter_id || "",
      chapter_no: subj.chapter_no !== undefined ? subj.chapter_no : (chSum.chapter_no || 0),
      chapter_title: subj.chapter_title || chSum.chapter_title || "",
    };
  }

  function recordWrongQuestion(q, chapterCtx, chosenKey, sourceMode) {
    if (!q || !q.id) return;
    const ctx = buildQuestionContext(chapterCtx);
    const prev = state.collections.wrong[q.id];
    state.collections.wrong[q.id] = {
      question: q,
      ...ctx,
      last_chosen: chosenKey,
      wrong_count: (prev && Number.isFinite(prev.wrong_count) ? prev.wrong_count : 0) + 1,
      source_mode: sourceMode,
      updated_at: Date.now(),
    };
    saveStorageMap(STORAGE_KEYS.wrong, state.collections.wrong);
    updateHeaderCollectionCounts();
  }

  function removeWrongQuestion(qid) {
    if (!state.collections.wrong[qid]) return;
    delete state.collections.wrong[qid];
    saveStorageMap(STORAGE_KEYS.wrong, state.collections.wrong);
    updateHeaderCollectionCounts();
  }

  function isSavedQuestion(qid) {
    return Boolean(state.collections.saved[qid]);
  }

  function toggleSavedQuestion(q, chapterCtx) {
    if (!q || !q.id) return false;
    if (state.collections.saved[q.id]) {
      delete state.collections.saved[q.id];
      saveStorageMap(STORAGE_KEYS.saved, state.collections.saved);
      updateHeaderCollectionCounts();
      return false;
    }
    const ctx = buildQuestionContext(chapterCtx);
    state.collections.saved[q.id] = {
      question: q,
      ...ctx,
      saved_at: Date.now(),
      updated_at: Date.now(),
    };
    saveStorageMap(STORAGE_KEYS.saved, state.collections.saved);
    updateHeaderCollectionCounts();
    return true;
  }

  function createSaveButton(q, chapterCtx, onToggle) {
    const btn = document.createElement("button");
    btn.type = "button";
    btn.className = "save-q-btn";
    const syncBtn = (saved) => {
      btn.setAttribute("aria-pressed", String(saved));
      btn.textContent = saved ? "★ সংরক্ষিত" : "☆ সংরক্ষণ";
    };
    syncBtn(isSavedQuestion(q.id));
    btn.addEventListener("click", () => {
      const nowSaved = toggleSavedQuestion(q, chapterCtx);
      syncBtn(nowSaved);
      if (onToggle) onToggle(nowSaved);
    });
    return btn;
  }

  function stopTimer() {
    if (state.session.timerId !== null) {
      clearInterval(state.session.timerId);
      state.session.timerId = null;
    }
  }

  function updateTopNavCurrent() {
    const active =
      state.currentView === "collection"
        ? state.collectionView.kind
        : "home";
    const map = [
      [els.navHomeBtn, active === "home"],
      [els.navWrongBtn, active === "wrong"],
      [els.navSavedBtn, active === "saved"],
    ];
    map.forEach(([btn, isCur]) => {
      if (!btn) return;
      if (isCur) btn.setAttribute("aria-current", "page");
      else btn.removeAttribute("aria-current");
    });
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
    updateTopNavCurrent();
    renderBreadcrumbs();
    syncHeaderHeight();
    window.scrollTo({ top: 0, behavior: "instant" });
  }

  function renderBreadcrumbs() {
    if (state.currentView === "home") {
      els.breadcrumbStrip.hidden = true;
      els.breadcrumbList.innerHTML = "";
      return;
    }

    const items = [];
    items.push({
      label: "বিষয়সমূহ",
      action: () => switchView("home"),
    });

    if (state.currentView === "collection") {
      items.push({
        label: state.collectionView.kind === "wrong" ? "ভুল প্রশ্ন অনুশীলন" : "সংরক্ষিত প্রশ্ন",
        action: null,
      });
    } else {
      if (state.selectedSubject) {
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
          label: chapterFullLabel(state.selectedChapterSummary),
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
        expertReview: "বিশেষজ্ঞ রিভিউ",
      };
      if (modeLabels[state.currentView]) {
        items.push({ label: modeLabels[state.currentView], action: null });
      }
    }

    els.breadcrumbStrip.hidden = items.length <= 1;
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
    updateHeaderCollectionCounts();
    if (typeof ResizeObserver !== "undefined" && els.siteHeader) {
      new ResizeObserver(syncHeaderHeight).observe(els.siteHeader);
    }
    syncHeaderHeight();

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

    document.getElementById("open-expert-review-btn").hidden = !(
      state.config.review_enabled && subj.chapters.length > 0
    );
    switchView("subject");
  }

  /* ========================================================================
     VIEW 3: CHAPTER SETUP
     ======================================================================== */
  function openChapterSetup(chapterSummary) {
    state.selectedChapterSummary = chapterSummary;
    state.setupOptions = { limit: null, shuffle: false, examOnly: false, examType: null, author: null };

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
    renderExamTypeChips();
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

  function renderExamTypeChips() {
    const ch = state.selectedChapterSummary;
    const entries = ch && ch.exam_type_counts ? Object.entries(ch.exam_type_counts) : [];
    if (!state.setupOptions.examOnly || entries.length < 2) {
      els.examTypeChips.hidden = true;
      els.examTypeChips.innerHTML = "";
      if (!state.setupOptions.examOnly) state.setupOptions.examType = null;
      return;
    }
    els.examTypeChips.hidden = false;
    els.examTypeChips.innerHTML = "";
    const options = [{ label: `সব পরীক্ষা (${toBnNumber(ch.exam_tagged_count)}টি)`, value: null }];
    entries.forEach(([name, count]) => options.push({ label: `${name} (${toBnNumber(count)}টি)`, value: name }));
    options.forEach((opt) => {
      const btn = document.createElement("button");
      btn.type = "button";
      btn.className = "limit-chip" + (state.setupOptions.examType === opt.value ? " is-selected" : "");
      btn.textContent = opt.label;
      btn.addEventListener("click", () => {
        state.setupOptions.examType = opt.value;
        renderExamTypeChips();
        renderLimitChips();
        updateEstimatedTime();
      });
      els.examTypeChips.appendChild(btn);
    });
  }

  function getExamCountForSetup(ch) {
    const t = state.setupOptions.examType;
    if (t && ch.exam_type_counts && ch.exam_type_counts[t] !== undefined) return ch.exam_type_counts[t];
    return ch.exam_tagged_count;
  }

  function getAvailableCountForSetup() {
    const ch = state.selectedChapterSummary;
    if (!ch) return 0;
    const examCount = getExamCountForSetup(ch);
    if (state.setupOptions.author && ch.author_counts && ch.author_counts[state.setupOptions.author]) {
      const authorTotal = ch.author_counts[state.setupOptions.author];
      return state.setupOptions.examOnly ? Math.min(authorTotal, examCount) : authorTotal;
    }
    return state.setupOptions.examOnly ? examCount : ch.question_count;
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
    if (state.setupOptions.examOnly && state.setupOptions.examType) params.set("exam_type", state.setupOptions.examType);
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
        <div class="q-meta-right">${verdictBadgeHtml}</div>
      </div>
      <p class="q-stem">${escapeHtml(q.question)}</p>
      ${statementsHtml}
    `;
  }

  function buildSolutionDetailsHtml(q, openByDefault = false) {
    const correctLabel = OPTION_LABELS_BN[q.answer] || q.answer;
    const correctText = q.options[q.answer];
    const sourceInfo = q.source
      ? `<p class="solution-source"><strong>মূল সূত্র (PDF):</strong> ${escapeHtml(q.source.raw_fact)} <span>(${q.source.book_page ? `বইয়ের পৃষ্ঠা ${toBnNumber(q.source.book_page)}, PDF ${toBnNumber(q.source.page)}` : `${escapeHtml(q.source.pdf)}, পৃষ্ঠা ${toBnNumber(q.source.page)}`}${q.source.section ? `, ${escapeHtml(q.source.section)}` : ""}, ক্রমিক ${escapeHtml(q.source.fact_no)})</span></p>`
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
    card.querySelector(".q-meta-right").appendChild(createSaveButton(q, state.session.chapter));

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
          if (key !== q.answer) {
            recordWrongQuestion(q, state.session.chapter, key, "practice");
          }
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
      card.querySelector(".q-meta-right").appendChild(createSaveButton(q, ch));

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
        recordWrongQuestion(q, state.session.chapter, chosen, "test");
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
    els.resultWrongPracticeBtn.hidden = res.wrongCount === 0;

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
      card.querySelector(".q-meta-right").appendChild(createSaveButton(q, state.session.chapter));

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

  /* ========================================================================
     VIEW: EXPERT REVIEW
     A subject expert marks each question ঠিক আছে / ভুল / সন্দেহজনক (saved on this computer
     via /api/review/...). See app/expert_review.py.
     ======================================================================== */
  const XR_PAGE_SIZE = 10;
  const XR_STATUS = [
    { key: "unreviewed", label: "রিভিউ বাকি" },
    { key: "all", label: "সব" },
    { key: "wrong", label: "ভুল" },
    { key: "doubt", label: "সন্দেহজনক" },
    { key: "ok", label: "ঠিক আছে" },
    { key: "stale", label: "পরিবর্তিত — আবার দেখুন" },
  ];
  const XR_VERDICTS = [
    { key: "ok", label: "✓ ঠিক আছে", cls: "xr-v-ok" },
    { key: "wrong", label: "✕ ভুল", cls: "xr-v-wrong" },
    { key: "doubt", label: "? সন্দেহজনক", cls: "xr-v-doubt" },
  ];
  const XR_CAT_BADGES = {
    needs_review: "রিভিউ দরকার",
    corrected: "সংশোধনী আছে",
    flagged: "ভেরিফায়ার ফ্ল্যাগ",
    timebound: "সময়নির্ভর",
    exam: "বিগত পরীক্ষা",
  };
  const XR_STATUS_LABEL = {
    unreviewed: "রিভিউ বাকি",
    ok: "ঠিক আছে",
    wrong: "ভুল",
    doubt: "সন্দেহজনক",
    stale: "প্রশ্ন বদলেছে — আবার দেখুন",
  };
  // Default list when the review page opens: the first of these categories that has questions.
  const XR_DEFAULT_CATS = ["needs_review", "corrected", "flagged", "all"];
  state.xr = { scope: null, status: "unreviewed", page: 0, items: [], overview: null };

  const xrEls = {
    openBtn: document.getElementById("open-expert-review-btn"),
    backBtn: document.getElementById("xr-back-btn"),
    exportBtn: document.getElementById("xr-export-btn"),
    heading: document.getElementById("xr-heading"),
    reviewer: document.getElementById("xr-reviewer"),
    progress: document.getElementById("xr-progress"),
    categoryChips: document.getElementById("xr-category-chips"),
    setSelect: document.getElementById("xr-set-select"),
    statusChips: document.getElementById("xr-status-chips"),
    listMeta: document.getElementById("xr-list-meta"),
    list: document.getElementById("xr-list"),
    pager: document.getElementById("xr-pager"),
  };

  const xrSubjectId = () => (state.selectedSubject ? state.selectedSubject.id : null);

  function openExpertReview() {
    if (!state.config.review_enabled || !state.selectedSubject) return;
    state.selectedChapterSummary = null;
    xrEls.heading.textContent = `বিশেষজ্ঞ রিভিউ — ${state.selectedSubject.name_bn}`;
    xrEls.reviewer.value = localStorage.getItem("xrReviewer") || "";
    xrEls.exportBtn.href = `/api/review/${encodeURIComponent(xrSubjectId())}/export`;
    switchView("expertReview");
    state.xr.scope = null;
    state.xr.overview = null;
    renderXrStatusChips();
    loadXrOverview().then(() => loadXrItems());
  }

  async function loadXrOverview() {
    const res = await fetch(`/api/review/${encodeURIComponent(xrSubjectId())}/overview`);
    if (!res.ok) return;
    state.xr.overview = await res.json();
    if (!state.xr.scope) {
      const cats = state.xr.overview.categories;
      const first = XR_DEFAULT_CATS.map((k) => cats.find((c) => c.key === k)).find((c) => c && c.total > 0);
      state.xr.scope = `cat:${first ? first.key : "all"}`;
    }
    renderXrOverview();
  }

  function xrCountText(t) {
    return `${toBnNumber(t.reviewed)}/${toBnNumber(t.total)}`;
  }

  function renderXrOverview() {
    const ov = state.xr.overview;
    if (!ov) return;
    const all = ov.categories.find((c) => c.key === "all");
    const pct = all.total ? Math.round((all.reviewed / all.total) * 100) : 0;
    xrEls.progress.innerHTML = `
      <div class="xr-progress-bar" role="progressbar" aria-valuemin="0" aria-valuemax="100" aria-valuenow="${pct}">
        <span style="width:${pct}%"></span>
      </div>
      <div class="xr-progress-stats">
        <span>মোট রিভিউ: <strong>${xrCountText(all)}</strong> (${toBnNumber(pct)}%)</span>
        <span class="xr-stat-ok">ঠিক আছে ${toBnNumber(all.ok)}</span>
        <span class="xr-stat-wrong">ভুল ${toBnNumber(all.wrong)}</span>
        <span class="xr-stat-doubt">সন্দেহজনক ${toBnNumber(all.doubt)}</span>
        ${all.stale ? `<span class="xr-stat-stale">পরিবর্তিত ${toBnNumber(all.stale)}</span>` : ""}
      </div>
    `;

    xrEls.categoryChips.innerHTML = "";
    ov.categories.forEach((c) => {
      if (c.key === "needs_review" && !c.total) return; // subject has no needs-review list
      const btn = document.createElement("button");
      btn.type = "button";
      btn.className = "limit-chip" + (state.xr.scope === `cat:${c.key}` ? " is-selected" : "");
      btn.title = c.hint;
      btn.textContent = `${c.label} (${xrCountText(c)})`;
      btn.addEventListener("click", () => {
        state.xr.scope = `cat:${c.key}`;
        xrEls.setSelect.value = "";
        renderXrOverview();
        loadXrItems();
      });
      xrEls.categoryChips.appendChild(btn);
    });

    const current = state.xr.scope.startsWith("set:") ? state.xr.scope.slice(4) : "";
    const groups = new Map();
    ov.sets.forEach((s) => {
      if (!groups.has(s.paper)) groups.set(s.paper, []);
      groups.get(s.paper).push(s);
    });
    xrEls.setSelect.innerHTML = `<option value="">— সেট নির্বাচন —</option>`;
    for (const [paper, list] of groups.entries()) {
      const og = document.createElement("optgroup");
      og.label = paper || state.selectedSubject.name_bn;
      list.forEach((s) => {
        const opt = document.createElement("option");
        opt.value = s.chapter_id;
        opt.textContent = `${chapterFullLabel(s)} — ${xrCountText(s)}${s.wrong + s.doubt ? ` · ভুল/সন্দেহ ${toBnNumber(s.wrong + s.doubt)}` : ""}`;
        if (s.chapter_id === current) opt.selected = true;
        og.appendChild(opt);
      });
      xrEls.setSelect.appendChild(og);
    }
  }

  function renderXrStatusChips() {
    xrEls.statusChips.innerHTML = "";
    XR_STATUS.forEach((s) => {
      const btn = document.createElement("button");
      btn.type = "button";
      btn.className = "limit-chip" + (state.xr.status === s.key ? " is-selected" : "");
      btn.textContent = s.label;
      btn.addEventListener("click", () => {
        state.xr.status = s.key;
        renderXrStatusChips();
        loadXrItems();
      });
      xrEls.statusChips.appendChild(btn);
    });
  }

  async function loadXrItems() {
    xrEls.listMeta.textContent = "লোড হচ্ছে…";
    xrEls.list.innerHTML = "";
    xrEls.pager.innerHTML = "";
    const params = new URLSearchParams({ scope: state.xr.scope, status: state.xr.status });
    const res = await fetch(`/api/review/${encodeURIComponent(xrSubjectId())}/questions?${params}`);
    if (!res.ok) {
      xrEls.listMeta.textContent = "প্রশ্ন লোড করা যায়নি।";
      return;
    }
    const data = await res.json();
    state.xr.items = data.items;
    state.xr.page = 0;
    renderXrList();
  }

  function renderXrList() {
    const items = state.xr.items;
    const pages = Math.max(1, Math.ceil(items.length / XR_PAGE_SIZE));
    state.xr.page = Math.min(state.xr.page, pages - 1);
    const start = state.xr.page * XR_PAGE_SIZE;
    const slice = items.slice(start, start + XR_PAGE_SIZE);

    xrEls.listMeta.textContent = items.length
      ? `${toBnNumber(items.length)}টি প্রশ্ন — দেখানো হচ্ছে ${toBnNumber(start + 1)}–${toBnNumber(start + slice.length)}`
      : "এই ফিল্টারে কোনো প্রশ্ন নেই।";
    xrEls.list.innerHTML = "";
    slice.forEach((item, i) => xrEls.list.appendChild(buildXrCard(item, start + i)));

    xrEls.pager.innerHTML = "";
    if (pages > 1) {
      const mk = (label, page, disabled) => {
        const b = document.createElement("button");
        b.type = "button";
        b.className = "btn btn-outline";
        b.textContent = label;
        b.disabled = disabled;
        b.addEventListener("click", () => {
          state.xr.page = page;
          renderXrList();
          xrEls.listMeta.scrollIntoView({ behavior: "smooth", block: "start" });
        });
        return b;
      };
      xrEls.pager.appendChild(mk("← আগের পাতা", state.xr.page - 1, state.xr.page === 0));
      const info = document.createElement("span");
      info.className = "xr-pager-info";
      info.textContent = `পাতা ${toBnNumber(state.xr.page + 1)} / ${toBnNumber(pages)}`;
      xrEls.pager.appendChild(info);
      xrEls.pager.appendChild(mk("পরের পাতা →", state.xr.page + 1, state.xr.page >= pages - 1));
    }
  }

  function buildXrCard(item, index) {
    const q = item.question;
    const src = q.source || {};
    const card = document.createElement("article");
    card.className = `question-card xr-card xr-status-${item.status}`;

    const catBadges = item.categories
      .filter((c) => XR_CAT_BADGES[c])
      .map((c) => `<span class="xr-badge xr-badge-${c}">${XR_CAT_BADGES[c]}</span>`)
      .join("");
    const pageText = src.book_page
      ? `বইয়ের পৃষ্ঠা ${toBnNumber(src.book_page)} (PDF ${toBnNumber(src.page)})`
      : `PDF পৃষ্ঠা ${toBnNumber(src.page)}`;
    const flagsHtml = item.verifier_flags.length
      ? `<div class="xr-flags"><strong>ভেরিফায়ার ফ্ল্যাগ:</strong><ul>${item.verifier_flags
          .map((f) => `<li>${escapeHtml(f)}</li>`)
          .join("")}</ul></div>`
      : "";
    const r = item.review;

    card.innerHTML = `
      <div class="xr-card-top">
        <span class="chapter-no-pill">${escapeHtml(chapterFullLabel(item))}</span>
        <span class="xr-ref">ক্রমিক ${escapeHtml(src.fact_no || "")} · ${pageText}</span>
        <span class="xr-status-badge">${XR_STATUS_LABEL[item.status] || ""}</span>
      </div>
      ${catBadges ? `<div class="xr-badges">${catBadges}</div>` : ""}
      ${buildQuestionHeaderHtml(q, index)}
      <div class="options-grid"></div>
      <div class="xr-detail">
        <p><strong>ব্যাখ্যা:</strong> ${escapeHtml(q.explanation || "")}</p>
        <p class="solution-source"><strong>বইয়ে ছাপা তথ্য:</strong> ${escapeHtml(src.raw_fact || "")}${src.section ? ` <span>(${escapeHtml(src.section)})</span>` : ""}</p>
        ${src.correction ? `<p class="solution-correction"><strong>সংশোধনী:</strong> ${escapeHtml(src.correction)}</p>` : ""}
        ${item.review_note ? `<p class="xr-review-note"><strong>রিভিউ দরকার কেন:</strong> ${escapeHtml(item.review_note)}</p>` : ""}
        ${flagsHtml}
        <a class="xr-page-link" href="/api/page-image/${encodeURIComponent(xrSubjectId())}/${encodeURIComponent(src.page)}" target="_blank" rel="noopener">বইয়ের পৃষ্ঠা দেখুন ↗</a>
      </div>
      <div class="xr-review-box">
        <div class="xr-verdicts"></div>
        <label class="xr-field"><span>মন্তব্য (কী ভুল, কেন, সূত্র)</span>
          <textarea class="xr-comment" rows="2" maxlength="4000">${escapeHtml(r ? r.comment || "" : "")}</textarea></label>
        <label class="xr-field"><span>সঠিক উত্তর / প্রস্তাবিত সংশোধন (ঐচ্ছিক)</span>
          <input type="text" class="xr-suggested" maxlength="1000" value="${escapeHtml(r ? r.suggested || "" : "")}"></label>
        <p class="xr-saved">${
          r
            ? `সংরক্ষিত: <strong>${XR_STATUS_LABEL[r.verdict]}</strong> — ${escapeHtml(r.reviewer || "")}, ${escapeHtml((r.at || "").replace("T", " "))}${
                item.status === "stale" ? " · <em>এরপর প্রশ্নটি বদলানো হয়েছে</em>" : ""
              }`
            : "মন্তব্য লিখে (প্রয়োজনে) একটি মতামত বাটনে চাপুন — সাথে সাথে সংরক্ষিত হবে।"
        }</p>
      </div>
    `;

    const grid = card.querySelector(".options-grid");
    ["a", "b", "c", "d"].forEach((key) => {
      const opt = document.createElement("div");
      opt.className = "option-btn" + (key === q.answer ? " is-correct" : "");
      opt.innerHTML = `
        <span class="omr-bubble">${OPTION_LABELS_BN[key]}</span>
        <span class="option-text">${escapeHtml(q.options[key])}</span>
        ${key === q.answer ? `<span class="option-marker">✓ নির্ধারিত উত্তর</span>` : ""}
      `;
      grid.appendChild(opt);
    });

    const vbox = card.querySelector(".xr-verdicts");
    XR_VERDICTS.forEach((v) => {
      const b = document.createElement("button");
      b.type = "button";
      b.className = `btn xr-verdict ${v.cls}` + (r && r.verdict === v.key && item.status !== "stale" ? " is-active" : "");
      b.textContent = v.label;
      b.addEventListener("click", () => saveXrReview(item, v.key, card));
      vbox.appendChild(b);
    });
    if (r) {
      const clear = document.createElement("button");
      clear.type = "button";
      clear.className = "btn btn-ghost xr-clear";
      clear.textContent = "মতামত মুছুন";
      clear.addEventListener("click", () => clearXrReview(item, card));
      vbox.appendChild(clear);
    }
    return card;
  }

  function replaceXrCard(item, card) {
    const idx = state.xr.items.indexOf(item);
    card.replaceWith(buildXrCard(item, idx));
  }

  async function saveXrReview(item, verdict, card) {
    const reviewer = xrEls.reviewer.value.trim();
    if (!reviewer) {
      xrEls.reviewer.focus();
      xrEls.reviewer.classList.add("is-missing");
      card.querySelector(".xr-saved").textContent = "আগে উপরে রিভিউয়ারের নাম লিখুন।";
      return;
    }
    const comment = card.querySelector(".xr-comment").value;
    const suggested = card.querySelector(".xr-suggested").value;
    if (verdict !== "ok" && !comment.trim() && !suggested.trim()) {
      card.querySelector(".xr-saved").textContent = "ভুল বা সন্দেহজনক হলে কী সমস্যা তা মন্তব্যে লিখুন, তারপর আবার চাপুন।";
      card.querySelector(".xr-comment").focus();
      return;
    }
    const res = await fetch(
      `/api/review/${encodeURIComponent(xrSubjectId())}/questions/${encodeURIComponent(item.question.id)}`,
      {
        method: "PUT",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ verdict, reviewer, comment, suggested }),
      }
    );
    if (!res.ok) {
      card.querySelector(".xr-saved").textContent = "সংরক্ষণ করা যায়নি — সার্ভার চালু আছে কি না দেখুন।";
      return;
    }
    const data = await res.json();
    item.review = data.review;
    item.status = data.status;
    replaceXrCard(item, card);
    loadXrOverview();
  }

  async function clearXrReview(item, card) {
    const res = await fetch(
      `/api/review/${encodeURIComponent(xrSubjectId())}/questions/${encodeURIComponent(item.question.id)}`,
      { method: "DELETE" }
    );
    if (!res.ok) return;
    item.review = null;
    item.status = "unreviewed";
    replaceXrCard(item, card);
    loadXrOverview();
  }

  xrEls.openBtn.addEventListener("click", openExpertReview);
  xrEls.backBtn.addEventListener("click", () => openSubject(xrSubjectId()));
  xrEls.reviewer.addEventListener("input", () => {
    xrEls.reviewer.classList.remove("is-missing");
    localStorage.setItem("xrReviewer", xrEls.reviewer.value.trim());
  });
  xrEls.setSelect.addEventListener("change", () => {
    if (!xrEls.setSelect.value) return;
    state.xr.scope = `set:${xrEls.setSelect.value}`;
    renderXrOverview();
    loadXrItems();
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
    renderExamTypeChips();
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

  /* ========================================================================
     VIEW 7: WRONG ANSWERS & SAVED QUESTIONS (STUDY & PRACTICE)
     ======================================================================== */
  function getCollectionEntries(kind, subjectFilter = "all") {
    const map = state.collections[kind] || {};
    let items = Object.values(map).filter((entry) => entry && entry.question && entry.question.id);
    if (subjectFilter && subjectFilter !== "all") {
      items = items.filter((entry) => entry.subject_id === subjectFilter);
    }
    items.sort((a, b) => (b.updated_at || 0) - (a.updated_at || 0));
    return items;
  }

  function getOrderedCollectionEntries() {
    const cv = state.collectionView;
    const items = getCollectionEntries(cv.kind, cv.subjectFilter);
    if (!cv.shuffleOrder || !cv.shuffledIds) return items;
    const byId = new Map(items.map((it) => [it.question.id, it]));
    const ordered = [];
    cv.shuffledIds.forEach((id) => {
      if (byId.has(id)) {
        ordered.push(byId.get(id));
        byId.delete(id);
      }
    });
    for (const rest of byId.values()) ordered.push(rest);
    return ordered;
  }

  function openCollectionView(kind) {
    state.collectionView = {
      kind,
      subjectFilter: "all",
      mode: "practice",
      shuffleOrder: false,
      shuffledIds: null,
      practiceAnswers: {},
    };
    renderCollectionView();
    switchView("collection");
  }

  function renderCollectionView() {
    const cv = state.collectionView;
    const isWrong = cv.kind === "wrong";
    const allItems = getCollectionEntries(cv.kind, "all");
    const filteredItems = getOrderedCollectionEntries();

    els.colBanner.style.setProperty(
      "--subj-accent",
      isWrong ? "var(--accent-crimson)" : "#0f2421"
    );
    els.colTag.textContent = isWrong ? "WRONG ANSWERS" : "SAVED QUESTIONS";
    els.colHeading.textContent = isWrong
      ? "ভুল প্রশ্নের অনুশীলন ও অধ্যয়ন"
      : "সংরক্ষিত প্রশ্ন (Saved)";
    els.colSub.textContent = isWrong
      ? "প্র্যাকটিস বা টেস্ট মোডে যেসব প্রশ্নের উত্তর ভুল হয়েছে, সেগুলো এখানে সংরক্ষিত থাকে। বিষয় অনুযায়ী ফিল্টার করে পুনরায় অনুশীলন বা অধ্যয়ন করুন।"
      : "প্র্যাকটিস, টেস্ট বা রিভিউ থেকে সংরক্ষণ করা গুরুত্বপূর্ণ প্রশ্নগুলো এখানে পাবেন। বিষয় অনুযায়ী ফিল্টার করে অনুশীলন বা অধ্যয়ন করুন।";

    els.colBannerCounts.innerHTML = `
      <span class="pill-stat pill-neutral">মোট: ${toBnNumber(allItems.length)}</span>
      <span class="pill-stat ${isWrong ? "pill-wrong" : "pill-right"}">প্রদর্শিত: ${toBnNumber(filteredItems.length)}</span>
    `;

    els.colClearBtn.disabled = filteredItems.length === 0;
    els.colClearBtn.textContent =
      cv.subjectFilter === "all" ? "সব মুছুন" : "এই বিষয়েরগুলো মুছুন";

    renderCollectionSubjectChips(allItems);
    syncCollectionToolbar(filteredItems);
    renderCollectionList(filteredItems);
  }

  function renderCollectionSubjectChips(allItems) {
    const cv = state.collectionView;
    const counts = {};
    allItems.forEach((it) => {
      const sid = it.subject_id || "unknown";
      counts[sid] = (counts[sid] || 0) + 1;
    });

    const subjects = (state.catalog && state.catalog.subjects) || [];
    const chips = [{ id: "all", label: "সকল বিষয়", count: allItems.length }];
    subjects.forEach((s) => {
      chips.push({ id: s.id, label: s.name_bn, count: counts[s.id] || 0 });
    });

    els.colSubjectChips.innerHTML = "";
    chips.forEach((ch) => {
      const btn = document.createElement("button");
      btn.type = "button";
      const isSelected = cv.subjectFilter === ch.id;
      btn.className =
        "limit-chip" +
        (isSelected ? " is-selected" : "") +
        (ch.id !== "all" && ch.count === 0 ? " is-empty" : "");
      btn.setAttribute("aria-pressed", String(isSelected));
      btn.textContent = `${ch.label} (${toBnNumber(ch.count)})`;
      btn.addEventListener("click", () => {
        cv.subjectFilter = ch.id;
        cv.shuffledIds = null;
        cv.shuffleOrder = false;
        renderCollectionView();
      });
      els.colSubjectChips.appendChild(btn);
    });
  }

  function syncCollectionToolbar(items) {
    const cv = state.collectionView;
    const isPractice = cv.mode === "practice";
    els.colModePracticeBtn.classList.toggle("is-active", isPractice);
    els.colModePracticeBtn.setAttribute("aria-pressed", String(isPractice));
    els.colModeStudyBtn.classList.toggle("is-active", !isPractice);
    els.colModeStudyBtn.setAttribute("aria-pressed", String(!isPractice));

    els.colPracticeStats.hidden = !isPractice;
    els.colResetBtn.hidden = !isPractice;
    els.colShuffleBtn.classList.toggle("is-selected", cv.shuffleOrder);
    els.colShuffleBtn.setAttribute("aria-pressed", String(cv.shuffleOrder));

    if (isPractice) {
      let answered = 0;
      let right = 0;
      let wrong = 0;
      items.forEach((entry) => {
        const ans = cv.practiceAnswers[entry.question.id];
        if (ans) {
          answered += 1;
          if (ans === entry.question.answer) right += 1;
          else wrong += 1;
        }
      });
      els.colPrProgress.textContent = `সমাধান: ${toBnNumber(answered)} / ${toBnNumber(items.length)}`;
      els.colPrRight.textContent = `সঠিক: ${toBnNumber(right)}`;
      els.colPrWrong.textContent = `ভুল: ${toBnNumber(wrong)}`;
    }
  }

  function renderCollectionList(items) {
    const cv = state.collectionView;
    const isWrong = cv.kind === "wrong";
    els.colQuestionList.innerHTML = "";

    if (items.length === 0) {
      const emptyTitle =
        cv.subjectFilter === "all"
          ? isWrong
            ? "এখনো কোনো ভুল প্রশ্ন নেই"
            : "এখনো কোনো সংরক্ষিত প্রশ্ন নেই"
          : "এই বিষয়ে কোনো প্রশ্ন পাওয়া যায়নি";
      const emptyBody = isWrong
        ? "প্র্যাকটিস বা টেস্ট মোডে কোনো প্রশ্নের উত্তর ভুল হলে স্বয়ংক্রিয়ভাবে এখানে জমা হবে।"
        : "যেকোনো প্রশ্নের পাশে থাকা \"☆ সংরক্ষণ\" বাটনে ক্লিক করলে প্রশ্নটি এখানে জমা হবে।";
      els.colQuestionList.innerHTML = `
        <div class="empty-state">
          <h2>${emptyTitle}</h2>
          <p>${emptyBody}</p>
        </div>
      `;
      return;
    }

    items.forEach((entry, idx) => {
      const card = document.createElement("article");
      card.className = "question-card";
      renderSingleCollectionCard(card, entry, idx, items);
      els.colQuestionList.appendChild(card);
    });
  }

  function renderSingleCollectionCard(card, entry, idx, currentItems) {
    const cv = state.collectionView;
    const q = entry.question;
    const isWrongView = cv.kind === "wrong";
    const isPractice = cv.mode === "practice";
    const chosen = isPractice ? cv.practiceAnswers[q.id] || null : null;
    const isAnswered = chosen !== null;
    const isRight = isAnswered && chosen === q.answer;

    card.className = "question-card";
    if (isPractice && isAnswered) {
      card.classList.add(isRight ? "state-right" : "state-wrong");
    } else if (!isPractice && isWrongView) {
      card.classList.add("state-wrong");
    }

    let verdictHtml = "";
    if (isPractice && isAnswered) {
      verdictHtml = isRight
        ? `<span class="verdict-badge verdict-right">✓ সঠিক উত্তর</span>`
        : `<span class="verdict-badge verdict-wrong">✕ ভুল উত্তর</span>`;
    }

    const subjMeta =
      state.catalog &&
      state.catalog.subjects &&
      state.catalog.subjects.find((s) => s.id === entry.subject_id);
    const subjAccent = subjMeta ? subjMeta.accent : "var(--accent-clinical)";
    const chapText = entry.chapter_title
      ? chapterFullLabel({
          chapter_id: entry.chapter_id,
          chapter_no: entry.chapter_no || 0,
          chapter_title: entry.chapter_title,
        })
      : "";
    const prevWrongBadge =
      isWrongView && entry.last_chosen
        ? `<span class="q-wrong-meta-badge">আগে ভুল: (${OPTION_LABELS_BN[entry.last_chosen] || entry.last_chosen})${
            entry.wrong_count > 1 ? ` · ${toBnNumber(entry.wrong_count)} বার` : ""
          }</span>`
        : "";

    card.innerHTML = `
      <div class="q-context-row">
        ${entry.subject_name ? `<span class="q-subj-badge" style="--subj-accent:${escapeHtml(subjAccent)}">${escapeHtml(entry.subject_name)}</span>` : ""}
        ${chapText ? `<span class="q-chap-badge">${escapeHtml(chapText)}</span>` : ""}
        ${prevWrongBadge}
      </div>
      ${buildQuestionHeaderHtml(q, idx, verdictHtml)}
      <div class="options-grid"></div>
      <div class="solution-slot"></div>
    `;

    const metaRight = card.querySelector(".q-meta-right");
    metaRight.appendChild(
      createSaveButton(q, entry, (nowSaved) => {
        if (!isWrongView && !nowSaved) {
          delete cv.practiceAnswers[q.id];
          renderCollectionView();
        }
      })
    );

    if (isWrongView) {
      const rmBtn = document.createElement("button");
      rmBtn.type = "button";
      rmBtn.className = "remove-wrong-btn";
      rmBtn.textContent = isPractice && isRight ? "সমাধান হয়েছে ✓ (সরান)" : "তালিকা থেকে সরান";
      rmBtn.addEventListener("click", () => {
        removeWrongQuestion(q.id);
        delete cv.practiceAnswers[q.id];
        renderCollectionView();
      });
      metaRight.appendChild(rmBtn);
    }

    const grid = card.querySelector(".options-grid");
    ["a", "b", "c", "d"].forEach((key) => {
      const btn = document.createElement("button");
      btn.type = "button";
      btn.className = "option-btn";

      let marker = "";
      if (isPractice) {
        btn.disabled = isAnswered;
        if (isAnswered) {
          if (key === q.answer) {
            btn.classList.add("is-correct");
            marker = "✓ সঠিক";
          } else if (key === chosen) {
            btn.classList.add("is-wrong");
            marker = "✕ আপনার উত্তর";
          }
        }
      } else {
        btn.disabled = true;
        if (key === q.answer) {
          btn.classList.add("is-correct");
          marker = "✓ সঠিক উত্তর";
        } else if (isWrongView && key === entry.last_chosen) {
          btn.classList.add("is-wrong");
          marker = "✕ আগের ভুল উত্তর";
        }
      }

      btn.innerHTML = `
        <span class="omr-bubble">${OPTION_LABELS_BN[key]}</span>
        <span class="option-text">${escapeHtml(q.options[key])}</span>
        ${marker ? `<span class="option-marker">${marker}</span>` : ""}
      `;

      if (isPractice && !isAnswered) {
        btn.addEventListener("click", () => {
          cv.practiceAnswers[q.id] = key;
          if (key !== q.answer) {
            recordWrongQuestion(q, entry, key, "wrong_practice");
          }
          const updatedEntry =
            (isWrongView ? state.collections.wrong[q.id] : entry) || entry;
          renderSingleCollectionCard(card, updatedEntry, idx, currentItems);
          syncCollectionToolbar(getOrderedCollectionEntries());
        });
      }

      grid.appendChild(btn);
    });

    const solSlot = card.querySelector(".solution-slot");
    if (isPractice && !isAnswered) {
      solSlot.innerHTML = `<div class="solution-locked-note">সমাধান দেখার জন্য প্রথমে একটি অপশন নির্বাচন করুন।</div>`;
    } else {
      solSlot.innerHTML = buildSolutionDetailsHtml(q, true);
    }
  }

  els.navHomeBtn.addEventListener("click", () => switchView("home"));
  els.navWrongBtn.addEventListener("click", () => openCollectionView("wrong"));
  els.navSavedBtn.addEventListener("click", () => openCollectionView("saved"));
  document.getElementById("col-back-home-btn").addEventListener("click", () => switchView("home"));
  els.resultWrongPracticeBtn.addEventListener("click", () => openCollectionView("wrong"));

  els.colModePracticeBtn.addEventListener("click", () => {
    state.collectionView.mode = "practice";
    renderCollectionView();
  });
  els.colModeStudyBtn.addEventListener("click", () => {
    state.collectionView.mode = "study";
    renderCollectionView();
  });
  els.colShuffleBtn.addEventListener("click", () => {
    const cv = state.collectionView;
    cv.shuffleOrder = !cv.shuffleOrder;
    if (cv.shuffleOrder) {
      const ids = getCollectionEntries(cv.kind, cv.subjectFilter).map((it) => it.question.id);
      for (let i = ids.length - 1; i > 0; i -= 1) {
        const j = Math.floor(Math.random() * (i + 1));
        [ids[i], ids[j]] = [ids[j], ids[i]];
      }
      cv.shuffledIds = ids;
    } else {
      cv.shuffledIds = null;
    }
    renderCollectionView();
  });
  els.colResetBtn.addEventListener("click", () => {
    state.collectionView.practiceAnswers = {};
    renderCollectionView();
  });
  els.colClearBtn.addEventListener("click", () => {
    const cv = state.collectionView;
    const isWrong = cv.kind === "wrong";
    const items = getCollectionEntries(cv.kind, cv.subjectFilter);
    if (items.length === 0) return;
    const scopeText = cv.subjectFilter === "all" ? "সকল" : "এই বিষয়ের";
    const label = isWrong ? "ভুল প্রশ্ন" : "সংরক্ষিত প্রশ্ন";
    if (!window.confirm(`${scopeText} ${toBnNumber(items.length)}টি ${label} মুছে ফেলতে চান?`)) {
      return;
    }
    items.forEach((it) => {
      delete state.collections[cv.kind][it.question.id];
      delete cv.practiceAnswers[it.question.id];
    });
    saveStorageMap(STORAGE_KEYS[cv.kind], state.collections[cv.kind]);
    updateHeaderCollectionCounts();
    renderCollectionView();
  });

  els.colExportBtn.addEventListener("click", () => {
    const payload = {
      version: 1,
      exported_at: new Date().toISOString(),
      wrong: state.collections.wrong,
      saved: state.collections.saved,
    };
    const blob = new Blob([JSON.stringify(payload, null, 2)], { type: "application/json" });
    const url = URL.createObjectURL(blob);
    const a = document.createElement("a");
    a.href = url;
    a.download = `medical-final-prep-backup-${new Date().toISOString().slice(0, 10)}.json`;
    a.click();
    URL.revokeObjectURL(url);
  });

  els.colImportBtn.addEventListener("click", () => {
    els.colImportInput.click();
  });

  els.colImportInput.addEventListener("change", async (e) => {
    const file = e.target.files && e.target.files[0];
    e.target.value = "";
    if (!file) return;
    try {
      const parsed = JSON.parse(await file.text());
      if (!parsed || typeof parsed !== "object") throw new Error("Invalid file");
      const merge = (target, src) => {
        if (!src || typeof src !== "object" || Array.isArray(src)) return;
        for (const [qid, entry] of Object.entries(src)) {
          if (entry && entry.question && entry.question.id) {
            const existing = target[qid];
            if (!existing || (entry.updated_at || 0) >= (existing.updated_at || 0)) {
              target[qid] = entry;
            }
          }
        }
      };
      merge(state.collections.wrong, parsed.wrong);
      merge(state.collections.saved, parsed.saved);
      saveStorageMap(STORAGE_KEYS.wrong, state.collections.wrong);
      saveStorageMap(STORAGE_KEYS.saved, state.collections.saved);
      updateHeaderCollectionCounts();
      renderCollectionView();
      alert("ব্যাকআপ সফলভাবে রিস্টোর হয়েছে।");
    } catch {
      alert("বৈধ ব্যাকআপ JSON ফাইল নির্বাচন করুন।");
    }
  });

  initApp();
})();
