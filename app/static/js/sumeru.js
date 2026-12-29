/**
 * Sumeru Technologies — Corporate Client Interactive Script
 * Principle: "SIMPLE ON THE SURFACE. DEEP UNDERNEATH."
 */

/**
 * Shared live reduced-motion listener helper.
 * Immediately invokes callback whenever the user or DevTools toggles
 * prefers-reduced-motion without requiring a page reload.
 */
function onReducedMotionChange(callback) {
  if (!window.matchMedia) return;
  const mq = window.matchMedia('(prefers-reduced-motion: reduce)');
  const handler = (e) => callback(e.matches);
  if (typeof mq.addEventListener === 'function') {
    mq.addEventListener('change', handler);
  } else if (typeof mq.addListener === 'function') {
    mq.addListener(handler);
  }
}

document.addEventListener('DOMContentLoaded', () => {
  initThemeToggle();
  initStickyHeader();
  initMobileMenu();
  init4DApproach();
  initContactForm();
  initMegaMenuAccessibility();
  initExpandableCards();
  initHeroCameraPush();
  initHeroGravityCanvas();
  initHeroSapCanvas();
  initSapFullPageFlow();
  initPracticeReveal();
  initAdvisoryParallax();
  initArchitectureTree();
  initGlobalNetworkGlobe();
});

/**
 * 0. Persistent Accessible Dark / Light Theme Toggle
 * Persists user preference in localStorage ('sumeru-theme') and notifies
 * live canvases via 'sumeru-theme-change' event.
 */
function initThemeToggle() {
  const btn = document.getElementById('theme-toggle');
  if (!btn) return;

  const applyTheme = (theme, persist = false) => {
    const isDark = theme === 'dark';
    document.documentElement.setAttribute('data-theme', isDark ? 'dark' : 'light');
    btn.setAttribute('aria-pressed', isDark ? 'true' : 'false');
    btn.setAttribute('aria-label', isDark ? 'Switch to light mode' : 'Switch to dark mode');
    btn.setAttribute('title', isDark ? 'Switch to light mode' : 'Switch to dark mode');
    if (persist) {
      try {
        localStorage.setItem('sumeru-theme', isDark ? 'dark' : 'light');
      } catch (e) {
        // Ignore storage errors (private browsing, etc.)
      }
    }
    window.dispatchEvent(new CustomEvent('sumeru-theme-change', { detail: { theme: isDark ? 'dark' : 'light' } }));
  };

  const initial = document.documentElement.getAttribute('data-theme') === 'dark' ? 'dark' : 'light';
  applyTheme(initial, false);

  btn.addEventListener('click', () => {
    const current = document.documentElement.getAttribute('data-theme') === 'dark' ? 'dark' : 'light';
    applyTheme(current === 'dark' ? 'light' : 'dark', true);
  });
}

/**
 * 1. Sticky Header Behavior
 * Transparent/integrated at top, solid white with subtle shadow when scrolled
 */
function initStickyHeader() {
  const header = document.querySelector('.site-header');
  if (!header) return;

  const onScroll = () => {
    if (window.scrollY > 20) {
      header.classList.add('scrolled');
    } else {
      header.classList.remove('scrolled');
    }
  };

  window.addEventListener('scroll', onScroll, { passive: true });
  onScroll();
}

/**
 * 2. Mobile Navigation Drawer & Accordion Submenus
 */
function initMobileMenu() {
  const toggleBtn = document.querySelector('.mobile-menu-toggle');
  const drawer = document.querySelector('.mobile-nav-drawer');
  const overlay = document.querySelector('.mobile-nav-overlay');
  const closeBtn = document.querySelector('.mobile-nav-close');

  if (!toggleBtn || !drawer || !overlay) return;

  const openDrawer = () => {
    drawer.classList.add('open');
    overlay.classList.add('open');
    drawer.setAttribute('aria-hidden', 'false');
    toggleBtn.setAttribute('aria-expanded', 'true');
    document.body.style.overflow = 'hidden';
    if (closeBtn) closeBtn.focus();
  };

  const closeDrawer = () => {
    const wasOpen = drawer.classList.contains('open');
    drawer.classList.remove('open');
    overlay.classList.remove('open');
    drawer.setAttribute('aria-hidden', 'true');
    toggleBtn.setAttribute('aria-expanded', 'false');
    document.body.style.overflow = '';
    if (wasOpen) toggleBtn.focus();
  };

  toggleBtn.addEventListener('click', openDrawer);
  if (closeBtn) closeBtn.addEventListener('click', closeDrawer);
  overlay.addEventListener('click', closeDrawer);

  document.addEventListener('keydown', (e) => {
    if (e.key === 'Escape' && drawer.classList.contains('open')) {
      closeDrawer();
    }
  });

  // Accordions in mobile drawer
  const accordionHeaders = document.querySelectorAll('.mobile-accordion-header');
  accordionHeaders.forEach(btn => {
    btn.addEventListener('click', () => {
      const content = btn.nextElementSibling;
      const isOpen = content.classList.contains('open');
      
      // Close other accordions
      document.querySelectorAll('.mobile-accordion-content').forEach(c => c.classList.remove('open'));
      
      if (!isOpen) {
        content.classList.add('open');
      }
    });
  });
}

/**
 * 3. 4D Business Approach Interactive Timeline
 * Discover, Design, Deploy, Drive
 */
const APPROACH_DATA = {
  discover: {
    badge: "STAGE 01 — UNDERSTAND & SCOPE",
    heading: "Discover: Analyzing Business Objectives & Opportunities",
    body: "Sumeru Technologies works with you in partnership to understand your business, your existing technology, and your challenges and opportunities. This effort includes an analysis of industry trends, your existing technology infrastructure, organizational structure, immediate/long-term needs, and your vision for the future. The Sumeru Technologies team makes recommendations on initiatives that will maximize business impact. Through further discussion, this is translated into the clear vision and scope of the project.",
    highlights: [
      "Enterprise infrastructure & technical debt assessment",
      "Analysis of organizational structure & operational workflows",
      "Identification of immediate quick wins and multi-year strategic roadmap",
      "Collaborative project scope definition and executive alignment"
    ]
  },
  design: {
    badge: "STAGE 02 — ARCHITECTURE & BLUEPRINT",
    heading: "Design: Engineering Scalable, Future-Proof Solutions",
    body: "At this point alternatives are crafted to address your specific business opportunities. Our architected approach ensures a complete, scalable solution, one that integrates with your current environment and maps uniquely to your business initiatives. Design creates for you a competitive and strategic game plan. The end result is a well-articulated IT solution to the challenges facing your organization.",
    highlights: [
      "Solution blueprinting integrating seamlessly with existing ERP/legacy stack",
      "Evaluation of package vs custom build options to eliminate runaway cost",
      "Clean Core architecture preventing vendor lock-in and upgrade friction",
      "Security, compliance, and multi-tier disaster recovery planning"
    ]
  },
  deploy: {
    badge: "STAGE 03 — IMPLEMENTATION & RIGOR",
    heading: "Deploy: On-Time, On-Budget Solution Delivery",
    body: "With your requirements, approach and architecture defined, Sumeru Technologies applies experience and technical savvy to deploy your solution. Processes based upon industry best practices and our Solution Delivery tool sets keep your efforts on track and under control. The results — projects delivered on time, on-schedule and on the mark with quantified returns and direct business impacts.",
    highlights: [
      "Agile and phased execution governed by PMP and certified Scrum directors",
      "Rigorous quality assurance, automated test regression, and user acceptance",
      "Change management and comprehensive employee transition training",
      "Single point of accountability across hardware, software, and integration"
    ]
  },
  drive: {
    badge: "STAGE 04 — CONTINUOUS VALUE & 24x7 OPS",
    heading: "Drive: Ongoing Optimization & Global Managed Operations",
    body: "In the modern paradigm, your IT infrastructure is mission critical and hence needs to be managed and enhanced constantly. With your solution implemented, Sumeru Technologies provides post transition training, 24X7 application and infrastructure support, help-desk services, and systems operations. One of our National Practices is focused on Outsourcing and is capable of freeing you from daily systems management, allowing you to concentrate on your most strategic business programs.",
    highlights: [
      "24x7 remote database, ERP, and infrastructure management",
      "Dedicated offshore delivery teams in Hyderabad and Bangalore",
      "Proactive systems monitoring, patch management, and SLA enforcement",
      "Continuous process benchmarking and iterative enhancement"
    ]
  }
};

function init4DApproach() {
  const stepButtons = document.querySelectorAll('.approach-step-btn');
  const panel = document.querySelector('.approach-card-panel');
  if (!stepButtons.length || !panel) return;

  stepButtons.forEach(btn => {
    btn.addEventListener('click', () => {
      const stepKey = btn.dataset.step;
      const data = APPROACH_DATA[stepKey];
      if (!data) return;

      // Update button active state & ARIA
      stepButtons.forEach(b => {
        b.classList.remove('active');
        b.setAttribute('aria-selected', 'false');
      });
      btn.classList.add('active');
      btn.setAttribute('aria-selected', 'true');

      // Update panel content with smooth fade
      panel.style.opacity = '0.5';
      setTimeout(() => {
        const badgeEl = panel.querySelector('.approach-panel-badge');
        const headingEl = panel.querySelector('.approach-panel-heading');
        const bodyEl = panel.querySelector('.approach-panel-body');
        const listEl = panel.querySelector('.approach-highlights-list');

        if (badgeEl) badgeEl.textContent = data.badge;
        if (headingEl) headingEl.textContent = data.heading;
        if (bodyEl) bodyEl.textContent = data.body;
        
        if (listEl) {
          listEl.innerHTML = data.highlights.map(item => `
            <li>
              <svg width="18" height="18" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.5" stroke-linecap="round" stroke-linejoin="round">
                <polyline points="20 6 9 17 4 12"></polyline>
              </svg>
              <span>${item}</span>
            </li>
          `).join('');
        }
        panel.style.opacity = '1';
      }, 150);
    });
  });
}

/**
 * 4. Contact Form AJAX Submission with Backend Integration
 */
function initContactForm() {
  const form = document.getElementById('sumeru-contact-form');
  if (!form) return;

  form.addEventListener('submit', async (e) => {
    e.preventDefault();

    const submitBtn = form.querySelector('button[type="submit"]');
    const feedbackBox = document.getElementById('form-feedback');
    const originalText = submitBtn.innerHTML;

    // Collect data
    const formData = {
      full_name: form.elements['full_name'].value.trim(),
      company: form.elements['company'].value.trim(),
      business_email: form.elements['business_email'].value.trim(),
      phone: form.elements['phone'] ? form.elements['phone'].value.trim() : '',
      service_interested_in: form.elements['service_interested_in'].value,
      message: form.elements['message'].value.trim()
    };

    if (!formData.full_name || !formData.company || !formData.business_email || !formData.message) {
      if (feedbackBox) {
        feedbackBox.className = 'form-feedback error';
        feedbackBox.textContent = 'Please fill out all required fields.';
        feedbackBox.style.display = 'block';
      }
      return;
    }

    try {
      submitBtn.disabled = true;
      submitBtn.innerHTML = 'Sending Inquiry...';

      const response = await fetch('/api/contact/submit', {
        method: 'POST',
        headers: {
          'Content-Type': 'application/json'
        },
        body: JSON.stringify(formData)
      });

      const result = await response.json();

      if (response.ok) {
        if (feedbackBox) {
          feedbackBox.className = 'form-feedback success';
          feedbackBox.innerHTML = `<strong>Inquiry Dispatched Successfully!</strong><br/>Reference ID: <code>${result.reference_id}</code>.<br/>${result.message}`;
          feedbackBox.style.display = 'block';
        }
        form.reset();
      } else {
        throw new Error(result.detail || 'Failed to submit inquiry.');
      }
    } catch (err) {
      if (feedbackBox) {
        feedbackBox.className = 'form-feedback error';
        feedbackBox.textContent = err.message || 'A network error occurred. Please try again or contact HR@sumerutechnologies.com directly.';
        feedbackBox.style.display = 'block';
      }
    } finally {
      submitBtn.disabled = false;
      submitBtn.innerHTML = originalText;
    }
  });
}

/**
 * 5. Mega Menu Accessibility & Robust Interaction
 * - Debounced hover to prevent premature collapse
 * - Click-to-lock/toggle behavior
 * - Closes on link selection, outside click, or Escape key
 */
function initMegaMenuAccessibility() {
  const navItems = document.querySelectorAll('.nav-item');
  const siteHeader = document.querySelector('.site-header');
  let closeTimeout = null;
  let hoverOpenTimeout = null;
  let currentlyLockedItem = null;

  const closeAllMenus = () => {
    if (closeTimeout) {
      clearTimeout(closeTimeout);
      closeTimeout = null;
    }
    if (hoverOpenTimeout) {
      clearTimeout(hoverOpenTimeout);
      hoverOpenTimeout = null;
    }
    navItems.forEach(item => {
      item.classList.remove('menu-locked', 'menu-open', 'hover-active');
      const mega = item.querySelector('.mega-menu');
      if (mega) {
        mega.style.opacity = '';
        mega.style.visibility = '';
        mega.style.pointerEvents = '';
      }
    });
    currentlyLockedItem = null;
  };

  const openMenu = (item, lock = false) => {
    const mega = item.querySelector('.mega-menu');
    if (!mega) return;

    if (closeTimeout) {
      clearTimeout(closeTimeout);
      closeTimeout = null;
    }

    // Close any other open menu
    navItems.forEach(other => {
      if (other !== item) {
        other.classList.remove('menu-locked', 'menu-open', 'hover-active');
        const otherMega = other.querySelector('.mega-menu');
        if (otherMega) {
          otherMega.style.opacity = '';
          otherMega.style.visibility = '';
          otherMega.style.pointerEvents = '';
        }
      }
    });

    item.classList.add('menu-open', 'hover-active');
    if (lock) {
      item.classList.add('menu-locked');
      currentlyLockedItem = item;
    }
    mega.style.opacity = '1';
    mega.style.visibility = 'visible';
    mega.style.pointerEvents = 'auto';
  };

  navItems.forEach(item => {
    const link = item.querySelector('.nav-link');
    const mega = item.querySelector('.mega-menu');
    if (!link || !mega) return;

    // Click behavior: toggle lock
    link.addEventListener('click', (e) => {
      e.preventDefault(); // Prevent navigating top-level parent link if it has a mega menu
      const isAlreadyLocked = item.classList.contains('menu-locked');
      if (isAlreadyLocked) {
        closeAllMenus();
      } else {
        openMenu(item, true);
      }
    });

    // Mouseenter on nav item:
    item.addEventListener('mouseenter', () => {
      if (closeTimeout) {
        clearTimeout(closeTimeout);
        closeTimeout = null;
      }

      // If an item is already locked, only switch if user deliberately dwells on new item for 400ms
      if (currentlyLockedItem && currentlyLockedItem !== item) {
        if (hoverOpenTimeout) clearTimeout(hoverOpenTimeout);
        hoverOpenTimeout = setTimeout(() => {
          openMenu(item, false);
        }, 350);
        return;
      }

      // If this item is already open, cancel any close
      if (item.classList.contains('menu-open')) return;

      // Normal hover: smooth 100ms dwell before opening
      if (hoverOpenTimeout) clearTimeout(hoverOpenTimeout);
      hoverOpenTimeout = setTimeout(() => {
        openMenu(item, false);
      }, 100);
    });

    // Mouseleave on nav item:
    item.addEventListener('mouseleave', (e) => {
      if (hoverOpenTimeout) {
        clearTimeout(hoverOpenTimeout);
        hoverOpenTimeout = null;
      }

      // Check if moving into the mega-menu of this item
      const toEl = e.relatedTarget;
      if (toEl && (mega.contains(toEl) || mega === toEl)) {
        return; // Transitioning directly into submenu
      }

      // If locked, do not auto-close on mouseleave
      if (item.classList.contains('menu-locked')) return;

      // Grace period of 400ms before closing
      closeTimeout = setTimeout(() => {
        if (!item.classList.contains('menu-locked')) {
          item.classList.remove('menu-open', 'hover-active');
          mega.style.opacity = '';
          mega.style.visibility = '';
          mega.style.pointerEvents = '';
        }
      }, 400);
    });

    // Entering the mega-menu itself preserves open state
    mega.addEventListener('mouseenter', () => {
      if (closeTimeout) {
        clearTimeout(closeTimeout);
        closeTimeout = null;
      }
      item.classList.add('menu-open', 'hover-active');
    });

    // Leaving the mega-menu
    mega.addEventListener('mouseleave', (e) => {
      const toEl = e.relatedTarget;
      if (toEl && (item.contains(toEl) || item === toEl)) {
        return; // Moving back up to nav link
      }

      if (item.classList.contains('menu-locked')) return;

      closeTimeout = setTimeout(() => {
        if (!item.classList.contains('menu-locked')) {
          item.classList.remove('menu-open', 'hover-active');
          mega.style.opacity = '';
          mega.style.visibility = '';
          mega.style.pointerEvents = '';
        }
      }, 400);
    });

    // Submenu links: close menu on link selection
    const sublinks = mega.querySelectorAll('a');
    sublinks.forEach(sub => {
      sub.addEventListener('click', () => {
        closeAllMenus();
      });
    });

    // Keyboard tab navigation
    link.addEventListener('focus', () => {
      openMenu(item, false);
    });
  });

  // Click outside header closes all locked menus
  document.addEventListener('click', (e) => {
    const isInsideHeader = e.target.closest('.site-header');
    if (!isInsideHeader) {
      closeAllMenus();
    }
  });

  // Escape key closes menus
  document.addEventListener('keydown', (e) => {
    if (e.key === 'Escape') {
      closeAllMenus();
    }
  });
}

/**
 * 6. Interactive Vertical Rectangular Content Card System (Section 8)
 * Principle: "ELEGANT VERTICAL CARDS. RICH FLOATING RECTANGULAR DEEP-DIVE."
 */
function initExpandableCards() {
  const cards = document.querySelectorAll('.vcard');
  const overlay = document.getElementById('vcard-overlay');
  const panelBody = document.getElementById('floating-panel-body');
  const badgeEl = document.getElementById('floating-panel-badge');
  const hashEl = document.getElementById('floating-panel-hash');
  const closeBtn = document.getElementById('floating-panel-close-btn');
  const bottomCloseBtn = document.getElementById('floating-panel-bottom-close');
  
  if (!cards.length) return;

  // Load topics data from JSON script tag
  let topicsData = [];
  const scriptTag = document.getElementById('sumeru-topics-data');
  if (scriptTag) {
    try {
      topicsData = JSON.parse(scriptTag.textContent || '[]');
    } catch (err) {
      console.warn('Failed to parse sumeru-topics-data:', err);
    }
  }

  // Map by id and slug
  const topicsMap = new Map();
  topicsData.forEach(t => {
    if (t.id) topicsMap.set(t.id, t);
    if (t.slug) topicsMap.set(t.slug, t);
  });

  const escapeHtml = (unsafe) => {
    if (typeof unsafe !== 'string') return unsafe || '';
    return unsafe
      .replace(/&/g, "&amp;")
      .replace(/</g, "&lt;")
      .replace(/>/g, "&gt;")
      .replace(/"/g, "&quot;")
      .replace(/'/g, "&#039;");
  };

  let lastFocusedElement = null;

  const openCardModal = (cardId) => {
    const data = topicsMap.get(cardId);
    if (!data || !overlay || !panelBody) {
      // Fallback: smooth scroll to existing article in page if data not in JSON
      const fallbackTarget = document.getElementById(cardId);
      if (fallbackTarget) {
        fallbackTarget.scrollIntoView({ behavior: 'smooth', block: 'start' });
      }
      return;
    }

    lastFocusedElement = document.activeElement;

    // Header updates
    if (badgeEl) badgeEl.textContent = data.badge || 'ENTERPRISE PRACTICE';
    if (hashEl) hashEl.textContent = '#' + (data.id || cardId);

    // Build rich HTML body
    let bodyHtml = '';

    // 1. Large Top Image with Caption
    if (data.image && data.image.url) {
      bodyHtml += `
        <div class="floating-panel-image-wrap">
          <img src="${data.image.url}" alt="${data.image.alt || data.title}" width="580" height="400" class="floating-panel-image" loading="lazy" />
          ${data.image.caption ? `<div class="floating-panel-caption">${data.image.caption}</div>` : ''}
        </div>
      `;
    }

    // 2. Title & Lead
    bodyHtml += `
      <div>
        <h2 class="floating-panel-title">${data.title}</h2>
        ${data.lead ? `<p class="floating-panel-lead">${data.lead}</p>` : ''}
      </div>
    `;

    // 3. Researched Content / Narrative Sections
    if (Array.isArray(data.content_sections) && data.content_sections.length > 0) {
      data.content_sections.forEach(sec => {
        bodyHtml += `
          <div class="floating-panel-section">
            <h3 class="floating-panel-section-title">${sec.heading}</h3>
            <div class="floating-panel-section-text">${sec.body.replace(/\n\n/g, '<br/><br/>')}</div>
          </div>
        `;
      });
    } else if (Array.isArray(data.content)) {
      data.content.forEach(sec => {
        bodyHtml += `
          <div class="floating-panel-section">
            ${sec.heading ? `<h3 class="floating-panel-section-title">${sec.heading}</h3>` : ''}
            <div class="floating-panel-section-text">${(sec.body || '').replace(/\n\n/g, '<br/><br/>')}</div>
          </div>
        `;
      });
    } else if (typeof data.content === 'string' && data.content) {
      bodyHtml += `
        <div class="floating-panel-section">
          <div class="floating-panel-section-text">${data.content.replace(/\n\n/g, '<br/><br/>')}</div>
        </div>
      `;
    }

    // 4. Operational Methodology Stages (e.g. 4D or Practice Steps)
    if (Array.isArray(data.methodology) && data.methodology.length > 0) {
      bodyHtml += `
        <div class="floating-panel-section">
          <h4 style="font-size: 0.8125rem; font-weight: 800; color: #004A7F; letter-spacing: 0.06em; text-transform: uppercase; margin-bottom: 8px;">
            Execution Methodology &amp; Engineering Stages
          </h4>
          <div class="floating-methodology-grid">
            ${data.methodology.map(m => `
              <div class="floating-methodology-step">
                <div class="floating-methodology-num">${m.step}</div>
                <div class="floating-methodology-name">${m.name}</div>
                <p class="floating-methodology-desc">${m.desc}</p>
              </div>
            `).join('')}
          </div>
        </div>
      `;
    }

    // 5. Technologies & Deliverables Grid
    const hasTech = Array.isArray(data.technologies) && data.technologies.length > 0;
    const hasDeliv = Array.isArray(data.deliverables) && data.deliverables.length > 0;

    if (hasTech || hasDeliv) {
      bodyHtml += `<div class="floating-meta-grid">`;
      
      if (hasTech) {
        bodyHtml += `
          <div class="floating-meta-box">
            <h5 class="floating-meta-box-title">Supported Technologies &amp; Standards</h5>
            <div class="floating-pill-list">
              ${data.technologies.map(t => `<span class="floating-pill">${t}</span>`).join('')}
            </div>
          </div>
        `;
      }

      if (hasDeliv) {
        bodyHtml += `
          <div class="floating-meta-box">
            <h5 class="floating-meta-box-title">Enterprise Client Deliverables</h5>
            <ul class="floating-checklist">
              ${data.deliverables.map(d => `
                <li class="floating-checklist-item">
                  <svg width="15" height="15" viewBox="0 0 24 24" fill="none" stroke="#69B531" stroke-width="2.5" style="flex-shrink: 0; margin-top: 2px;">
                    <polyline points="20 6 9 17 4 12"></polyline>
                  </svg>
                  <span>${d}</span>
                </li>
              `).join('')}
            </ul>
          </div>
        `;
      }

      bodyHtml += `</div>`;
    }

    // 6. Topic Specific Q&A Governance
    if (data.qa && data.qa.q && data.qa.a) {
      bodyHtml += `
        <div class="floating-qa-box">
          <div class="floating-qa-tag">
            <svg width="14" height="14" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.5">
              <circle cx="12" cy="12" r="10"></circle>
              <path d="M9.09 9a3 3 0 0 1 5.83 1c0 2-3 3-3 3"></path>
              <line x1="12" y1="17" x2="12.01" y2="17"></line>
            </svg>
            <span>EXACT PRACTICE GOVERNANCE</span>
          </div>
          <div class="floating-qa-q">${data.qa.q}</div>
          <p class="floating-qa-a">${data.qa.a}</p>
        </div>
      `;
    }

    // 7. Verified Sources & Public References (Attribution)
    if (Array.isArray(data.sources) && data.sources.length > 0) {
      bodyHtml += `
        <div class="floating-sources-box">
          <div class="floating-sources-title">Verified Sources &amp; Public References:</div>
          <ul style="list-style: none; padding: 0; margin: 0; display: flex; flex-direction: column; gap: 6px;">
            ${data.sources.map(s => `
              <li>
                <a href="${s.url}" target="_blank" rel="noopener noreferrer" class="floating-source-link">
                  <svg width="12" height="12" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2"><path d="M10 13a5 5 0 0 0 7.54.54l3-3a5 5 0 0 0-7.07-7.07l-1.72 1.71"></path><path d="M14 11a5 5 0 0 0-7.54-.54l-3 3a5 5 0 0 0 7.07 7.07l1.71-1.71"></path></svg>
                  <span>${s.title}</span>
                </a>
                <span class="floating-source-meta">(${s.sourceType}${s.retrievedAt ? ` &bull; Ref ${s.retrievedAt.slice(0, 10)}` : ''})</span>
              </li>
            `).join('')}
          </ul>
        </div>
      `;
    }

    panelBody.innerHTML = bodyHtml;
    panelBody.scrollTop = 0;

    // Show modal
    overlay.classList.add('active');
    overlay.setAttribute('aria-hidden', 'false');
    document.body.style.overflow = 'hidden';

    // Update URL hash smoothly without jump
    if (history.replaceState) {
      history.replaceState(null, null, '#' + cardId);
    }

    // Accessibility focus
    if (closeBtn) closeBtn.focus();
  };

  const closeCardModal = () => {
    if (!overlay) return;
    overlay.classList.remove('active');
    overlay.setAttribute('aria-hidden', 'true');
    document.body.style.overflow = '';
    
    // Clear hash without scroll jump
    if (history.replaceState) {
      history.replaceState(null, null, window.location.pathname + window.location.search);
    }

    if (lastFocusedElement && typeof lastFocusedElement.focus === 'function') {
      lastFocusedElement.focus();
    }
  };

  // Expose globally for keyboard / programmatic triggers
  window.openCardModal = openCardModal;
  window.closeCardModal = closeCardModal;

  // Bind Card Click Triggers
  cards.forEach(card => {
    const cardId = card.getAttribute('data-card-id');
    if (!cardId) return;

    // Click whole card
    card.addEventListener('click', (e) => {
      // Don't trigger if user clicked a direct external link inside card
      if (e.target.closest('a') && !e.target.closest('.vcard-overlay-btn')) return;
      openCardModal(cardId);
    });

    // Keyboard support: Enter / Space expands card
    card.addEventListener('keydown', (e) => {
      if (e.key === 'Enter' || e.key === ' ') {
        e.preventDefault();
        openCardModal(cardId);
      }
    });

    // Expand button inside footer
    const expandBtn = card.querySelector('.vcard-expand-btn');
    if (expandBtn) {
      expandBtn.addEventListener('click', (e) => {
        e.stopPropagation();
        openCardModal(cardId);
      });
    }
  });

  // Modal Close Triggers
  if (closeBtn) closeBtn.addEventListener('click', closeCardModal);
  if (bottomCloseBtn) bottomCloseBtn.addEventListener('click', closeCardModal);

  // Click outside floating panel (on overlay backdrop)
  if (overlay) {
    overlay.addEventListener('click', (e) => {
      if (e.target === overlay) {
        closeCardModal();
      }
    });
  }

  // Keyboard Escape
  document.addEventListener('keydown', (e) => {
    if (e.key === 'Escape' && overlay && overlay.classList.contains('active')) {
      closeCardModal();
    }
  });

  // Deep-linking: auto-open if URL has hash matching a topic
  const initialHash = window.location.hash.replace('#', '');
  if (initialHash && topicsMap.has(initialHash)) {
    // Delay slightly to let initial render complete
    setTimeout(() => {
      openCardModal(initialHash);
    }, 150);
  }
}

/**
 * 7. Hero Scroll-Driven Camera Push (Brink / Spyker Preliator pacing)
 * Scales hero background gently from 1.00 to 1.04 on desktop scroll.
 */
function initHeroCameraPush() {
  const img = document.getElementById('hero-bg-img');
  const hero = document.querySelector('.hero-corporate');
  if (!img || !hero) return;

  const reduced = window.matchMedia('(prefers-reduced-motion: reduce)').matches;
  const desktop = window.matchMedia('(min-width: 901px)');
  if (reduced || !desktop.matches) return;

  let ticking = false;
  window.addEventListener('scroll', () => {
    if (!ticking) {
      ticking = true;
      requestAnimationFrame(() => {
        const progress = Math.min(Math.max(window.scrollY / (hero.offsetHeight * 0.85), 0), 1);
        img.style.setProperty('--hero-scale', (1 + progress * 0.04).toFixed(4));
        ticking = false;
      });
    }
  }, { passive: true });
}

/**
 * 8. Hero WebGL Mouse Gravitational Folding Canvas
 * Treats the mouse pointer as a heavy gravitational mass that bends and folds
 * the cinematic forest-river scene around the cursor with smooth spring damping.
 */
function initHeroGravityCanvas() {
  const canvas = document.getElementById('hero-gravity-canvas');
  const img = document.getElementById('hero-bg-img');
  const hero = document.querySelector('.hero-corporate');
  if (!canvas || !img || !hero) return;

  const reduced = window.matchMedia('(prefers-reduced-motion: reduce)').matches;
  const desktop = window.matchMedia('(min-width: 901px)');
  if (reduced || !desktop.matches) return;

  const gl = canvas.getContext('webgl', { alpha: false, antialias: false, powerPreference: 'high-performance' });
  if (!gl) return;

  const vsSource = `
    attribute vec2 a_pos;
    varying vec2 v_uv;
    void main() {
      v_uv = a_pos * 0.5 + 0.5;
      v_uv.y = 1.0 - v_uv.y;
      gl_Position = vec4(a_pos, 0.0, 1.0);
    }
  `;

  const fsSource = `
    precision mediump float;
    uniform sampler2D u_tex;
    uniform vec2 u_res;
    uniform vec2 u_imgRes;
    uniform vec2 u_mouse;
    uniform float u_mass;
    uniform float u_time;
    uniform float u_scroll;
    varying vec2 v_uv;

    vec2 coverUV(vec2 uv, vec2 res, vec2 imgRes, float zoom) {
      float canvasAspect = res.x / max(res.y, 1.0);
      float imgAspect = imgRes.x / max(imgRes.y, 1.0);
      vec2 scale = vec2(1.0);
      if (canvasAspect > imgAspect) {
        scale.y = imgAspect / canvasAspect;
      } else {
        scale.x = canvasAspect / imgAspect;
      }
      vec2 centered = (uv - 0.5) * scale / zoom + 0.5;
      return centered;
    }

    void main() {
      // Aspect-corrected distance from heavy mouse pointer
      float aspect = u_res.x / max(u_res.y, 1.0);
      vec2 diff = v_uv - u_mouse;
      diff.x *= aspect;
      float dist = length(diff);

      // Gravitational well + fabric folding distortion around heavy mouse pointer
      float radius = 0.36;
      float falloff = exp(-(dist * dist) / (radius * radius * 0.40));
      float foldWave = sin(dist * 28.0 - u_time * 2.6) * 0.006 * falloff;

      // Pull space inward toward the heavy cursor & add orbital fabric fold
      vec2 dir = dist > 0.0001 ? diff / dist : vec2(0.0);
      vec2 tangent = vec2(-dir.y, dir.x);
      vec2 gravityOffset = -dir * (0.055 * u_mass * falloff + foldWave * u_mass)
                           + tangent * (0.015 * u_mass * falloff * (1.0 - dist));
      gravityOffset.x /= aspect;

      // Subtle SAP enterprise data-stream pulse & architectural light flow
      float streamMask = smoothstep(0.25, 0.85, v_uv.x);
      float flowWave1 = sin(v_uv.x * 22.0 - u_time * 1.8 + v_uv.y * 8.0);
      float flowWave2 = cos(v_uv.y * 18.0 + u_time * 1.3 - v_uv.x * 12.0);
      vec2 dataOffset = vec2(
        (flowWave1 * 0.0018 + flowWave2 * 0.0009) * streamMask,
        (flowWave2 * 0.0011) * streamMask
      );

      // Gentle breathing depth push (1.00 -> 1.04 on scroll)
      float breath = sin(u_time * 0.45) * 0.006;
      vec2 drift = vec2(sin(u_time * 0.25) * 0.003, cos(u_time * 0.2) * 0.002);

      float zoom = 1.01 + breath + u_scroll * 0.04 + u_mass * 0.010 * falloff;
      vec2 sampleUV = coverUV(v_uv + gravityOffset + dataOffset + drift, u_res, u_imgRes, zoom);
      sampleUV = clamp(sampleUV, vec2(0.002), vec2(0.998));

      // Subtle SAP blue/green refraction rim around the gravitational cursor + data shimmer
      float rim = smoothstep(0.03, 0.16, dist) * (1.0 - smoothstep(0.16, 0.34, dist)) * u_mass;
      float dataPulse = (0.5 + 0.5 * sin(v_uv.x * 14.0 - u_time * 2.1 + v_uv.y * 5.0)) * streamMask * 0.025;
      vec3 color = texture2D(u_tex, sampleUV).rgb;
      color += vec3(0.05, 0.11, 0.16) * rim;
      color += vec3(0.02, 0.08, 0.12) * dataPulse;

      gl_FragColor = vec4(color, 1.0);
    }
  `;

  function compileShader(type, source) {
    const shader = gl.createShader(type);
    gl.shaderSource(shader, source);
    gl.compileShader(shader);
    if (!gl.getShaderParameter(shader, gl.COMPILE_STATUS)) {
      gl.deleteShader(shader);
      return null;
    }
    return shader;
  }

  const vs = compileShader(gl.VERTEX_SHADER, vsSource);
  const fs = compileShader(gl.FRAGMENT_SHADER, fsSource);
  if (!vs || !fs) return;

  const program = gl.createProgram();
  gl.attachShader(program, vs);
  gl.attachShader(program, fs);
  gl.linkProgram(program);
  if (!gl.getProgramParameter(program, gl.LINK_STATUS)) return;

  gl.useProgram(program);

  const buffer = gl.createBuffer();
  gl.bindBuffer(gl.ARRAY_BUFFER, buffer);
  gl.bufferData(gl.ARRAY_BUFFER, new Float32Array([-1, -1, 1, -1, -1, 1, 1, 1]), gl.STATIC_DRAW);
  const posLoc = gl.getAttribLocation(program, 'a_pos');
  gl.enableVertexAttribArray(posLoc);
  gl.vertexAttribPointer(posLoc, 2, gl.FLOAT, false, 0, 0);

  const uTex = gl.getUniformLocation(program, 'u_tex');
  const uRes = gl.getUniformLocation(program, 'u_res');
  const uImgRes = gl.getUniformLocation(program, 'u_imgRes');
  const uMouse = gl.getUniformLocation(program, 'u_mouse');
  const uMass = gl.getUniformLocation(program, 'u_mass');
  const uTime = gl.getUniformLocation(program, 'u_time');
  const uScroll = gl.getUniformLocation(program, 'u_scroll');

  const texture = gl.createTexture();
  gl.bindTexture(gl.TEXTURE_2D, texture);
  gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_WRAP_S, gl.CLAMP_TO_EDGE);
  gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_WRAP_T, gl.CLAMP_TO_EDGE);
  gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_MIN_FILTER, gl.LINEAR);
  gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_MAG_FILTER, gl.LINEAR);

  let imgWidth = 1376;
  let imgHeight = 768;
  let textureReady = false;

  const uploadTexture = () => {
    if (!img.complete || img.naturalWidth === 0) return;
    imgWidth = img.naturalWidth;
    imgHeight = img.naturalHeight;
    gl.bindTexture(gl.TEXTURE_2D, texture);
    gl.texImage2D(gl.TEXTURE_2D, 0, gl.RGBA, gl.RGBA, gl.UNSIGNED_BYTE, img);
    textureReady = true;
    canvas.classList.add('is-ready');
  };

  if (img.complete && img.naturalWidth > 0) {
    uploadTexture();
  } else {
    img.addEventListener('load', uploadTexture, { once: true });
  }

  const resize = () => {
    const dpr = Math.min(window.devicePixelRatio || 1, 1.2);
    const rect = canvas.getBoundingClientRect();
    canvas.width = Math.max(1, Math.floor(rect.width * dpr));
    canvas.height = Math.max(1, Math.floor(rect.height * dpr));
    gl.viewport(0, 0, canvas.width, canvas.height);
  };
  resize();
  window.addEventListener('resize', resize, { passive: true });

  const mouse = { x: 0.5, y: 0.5, targetX: 0.5, targetY: 0.5, mass: 0.0, targetMass: 0.0 };
  let isHeroVisible = true;
  let rafId = null;

  hero.addEventListener('mousemove', (e) => {
    const rect = hero.getBoundingClientRect();
    mouse.targetX = Math.min(Math.max((e.clientX - rect.left) / rect.width, 0), 1);
    mouse.targetY = Math.min(Math.max((e.clientY - rect.top) / rect.height, 0), 1);
    mouse.targetMass = 1.0;
  }, { passive: true });

  hero.addEventListener('mouseleave', () => {
    mouse.targetMass = 0.0;
  }, { passive: true });

  const obs = new IntersectionObserver((entries) => {
    isHeroVisible = entries[0].isIntersecting;
    if (isHeroVisible && !rafId) {
      rafId = requestAnimationFrame(render);
    }
  }, { threshold: 0.01 });
  obs.observe(hero);

  const startTime = performance.now();
  function render(now) {
    if (!isHeroVisible || document.hidden) {
      rafId = null;
      return;
    }
    if (textureReady) {
      mouse.x += (mouse.targetX - mouse.x) * 0.08;
      mouse.y += (mouse.targetY - mouse.y) * 0.08;
      mouse.mass += (mouse.targetMass - mouse.mass) * 0.06;

      const scrollProgress = Math.min(Math.max(window.scrollY / (hero.offsetHeight * 0.85), 0), 1);
      gl.uniform1i(uTex, 0);
      gl.uniform2f(uRes, canvas.width, canvas.height);
      gl.uniform2f(uImgRes, imgWidth, imgHeight);
      gl.uniform2f(uMouse, mouse.x, mouse.y);
      gl.uniform1f(uMass, mouse.mass);
      gl.uniform1f(uTime, (now - startTime) * 0.001);
      gl.uniform1f(uScroll, scrollProgress);
      gl.drawArrays(gl.TRIANGLE_STRIP, 0, 4);
    }
    rafId = requestAnimationFrame(render);
  }
  rafId = requestAnimationFrame(render);
}

/**
 * 9. Practice Cards Staggered Clip-Path Reveal (Codrops + Walton inspiration)
 */
function initPracticeReveal() {
  const grid = document.getElementById('practices-grid');
  if (!grid) return;

  const reduced = window.matchMedia('(prefers-reduced-motion: reduce)').matches;
  if (reduced) {
    grid.classList.add('practices-revealed');
    return;
  }

  const obs = new IntersectionObserver((entries, o) => {
    entries.forEach((entry) => {
      if (entry.isIntersecting) {
        grid.classList.add('practices-revealed');
        o.unobserve(entry.target);
      }
    });
  }, { threshold: 0.15 });
  obs.observe(grid);
}

/**
 * 10. Advisory Forest Parallax Push (Frequency Breathwork pacing)
 */
function initAdvisoryParallax() {
  const section = document.querySelector('.section-advisory-forest');
  const img = document.querySelector('.advisory-forest-img');
  if (!section || !img) return;

  const reduced = window.matchMedia('(prefers-reduced-motion: reduce)').matches;
  const desktop = window.matchMedia('(min-width: 901px)');
  if (reduced || !desktop.matches) return;

  let ticking = false;
  window.addEventListener('scroll', () => {
    if (!ticking) {
      ticking = true;
      requestAnimationFrame(() => {
        const rect = section.getBoundingClientRect();
        const vh = window.innerHeight;
        const progress = Math.min(Math.max((vh - rect.top) / (vh + rect.height), 0), 1);
        img.style.transform = `scale(${(1 + progress * 0.045).toFixed(4)}) translateY(${(-progress * 14).toFixed(2)}px)`;
        ticking = false;
      });
    }
  }, { passive: true });
}

/**
 * 11. Interactive SAP & Industries Architecture Tree + Inline Natural-Image Card
 * Clicking any tree node highlights it and updates the detail card below.
 * Clicking SAP or Industries in the header smoothly scrolls to #sap-architecture
 * and activates that tree automatically.
 */
function initArchitectureTree() {
  const section = document.getElementById('sap-architecture');
  if (!section) return;

  const eyebrowEl = document.getElementById('tree-eyebrow');
  const titleEl = document.getElementById('tree-title');
  const subtitleEl = document.getElementById('tree-subtitle');
  const rootPillEl = document.getElementById('tree-root-pill');
  const sapPanel = document.getElementById('tree-panel-sap');
  const indPanel = document.getElementById('tree-panel-industries');
  const tabs = document.querySelectorAll('[data-tree-switch]');

  const cardWrap = document.getElementById('sap-inline-card');
  const cardClose = document.getElementById('inline-card-close');
  const cardImg = document.getElementById('inline-card-img');
  const cardTitle = document.getElementById('inline-card-title');
  const cardDesc = document.getElementById('inline-card-desc');
  const cardBullets = document.getElementById('inline-card-bullets');
  const cardLink = document.getElementById('inline-card-link');

  const INLINE_DATA = {
    s4hana: {
      title: 'S/4HANA Migration',
      img: '/static/images/content/sap-clean-core.svg',
      desc: 'Transition legacy ECC estates to S/4HANA with deterministic downtime windows and clean data lineage.',
      bullets: ['Brownfield, Greenfield, and Selective Data Transition paths.', 'Pre-migration custom code remediation and simplification checks.', 'Validated cutover with automated reconciliation.'],
      url: '/solutions/sap'
    },
    'clean-core': {
      title: 'Clean Core',
      img: '/static/images/content/sap-clean-core.svg',
      desc: 'Keep the ERP core modification-free so upgrades stay effortless, predictable, and cloud-ready.',
      bullets: ['Decouple custom workflows onto SAP BTP side-by-side.', 'Retire redundant Z-code in favor of released standard APIs.', 'Maintain upgrade readiness across quarterly SAP release cycles.'],
      url: '/solutions/sap'
    },
    functional: {
      title: 'Functional Advisory',
      img: '/static/images/content/Strategy-Planning-1-580x400.jpg',
      desc: 'Align finance, supply chain, and procurement processes with industry-proven SAP best practices.',
      bullets: ['End-to-end Order-to-Cash and Record-to-Report harmonization.', 'TCO reduction and architectural debt discovery.', 'Executive governance with single-accountability leads.'],
      url: '/services/consulting'
    },
    btp: {
      title: 'SAP BTP Extensions',
      img: '/static/images/content/sap-btp-integration.svg',
      desc: 'Build resilient side-by-side extensions, Fiori apps, and event-driven workflows on SAP Business Technology Platform.',
      bullets: ['CAP and RAP cloud-native extension engineering.', 'Event Mesh and clean API orchestration across domains.', 'Role-based security and single sign-on governance.'],
      url: '/solutions/sap'
    },
    'api-int': {
      title: 'API & Integration Design',
      img: '/static/images/content/sap-btp-integration.svg',
      desc: 'Unify SAP, non-SAP, and open data lakes with fault-tolerant APIs and real-time CDC streaming.',
      bullets: ['SAP Integration Suite and Kafka event pipelines.', 'Apache Iceberg open lakehouse synchronization.', 'End-to-end observability and retry resilience.'],
      url: '/services/enterprise-solutions'
    },
    joule: {
      title: 'SAP AI & Joule',
      img: '/static/images/content/sap-ai-alm.svg',
      desc: 'Deploy private, zero-egress AI copilots and Joule workflows grounded in your governed enterprise data.',
      bullets: ['Sovereign vector pipelines with zero external data leakage.', 'Role-aware Joule copilots for finance and operations.', 'Human-in-the-loop auditability and compliance.'],
      url: '/services/information-management'
    },
    release: {
      title: 'Release Readiness',
      img: '/static/images/content/sap-ai-alm.svg',
      desc: 'Guarantee production stability with automated regression suites, performance baselines, and cutover drills.',
      bullets: ['Automated end-to-end business process test coverage.', 'Load and latency verification under peak transaction volume.', 'Deterministic rollback and hypercare playbooks.'],
      url: '/services/enterprise-solutions'
    },
    'cloud-alm': {
      title: 'SAP Cloud ALM',
      img: '/static/images/content/sap-ai-alm.svg',
      desc: 'Centralize implementation tracking, transport governance, and real-time health monitoring in SAP Cloud ALM.',
      bullets: ['Real-time synthetic and interface telemetry.', 'Clean transport traceability from dev to production.', 'Structured critical incident escalation workflows.'],
      url: '/services/outsourcing'
    },
    rise: {
      title: 'RISE with SAP',
      img: '/static/images/content/sap-rise-cloud.svg',
      desc: 'Plan cloud ERP responsibilities across the customer, SAP, and delivery teams.',
      bullets: ['Review operational boundaries, integrations, and service commitments.', 'Align Brownfield or Selective Data Transition with Clean Core governance.', 'Establish 24/7 follow-the-sun BASIS and Cloud ALM telemetry.'],
      url: '/solutions/sap'
    },
    'ind-healthcare': {
      title: 'Healthcare & Life Sciences',
      img: '/static/images/content/Healthcare.jpg',
      desc: 'Configurable systems to manage clinical, financial, and operational workflows under strict HIPAA standards.',
      bullets: ['HIPAA-compliant EHR and revenue-cycle integration.', 'Audit-ready patient data governance and lineage.', '24/7 high-availability clinical system support.'],
      url: '/industries/healthcare'
    },
    'ind-oilgas': {
      title: 'Oil & Gas Infrastructure',
      img: '/static/images/content/Oil-and-Gas.jpg',
      desc: 'Enterprise platforms supporting upstream exploration, capital asset lifecycle, and downstream distribution.',
      bullets: ['Upstream asset lifecycle and plant maintenance.', 'Downstream logistics and supply chain visibility.', 'Field-to-ERP telemetry and compliance reporting.'],
      url: '/industries/oil-gas'
    },
    'ind-manufacturing': {
      title: 'Manufacturing & MES',
      img: '/static/images/content/Manufacturing.jpg',
      desc: 'Enterprise-wide collaboration across shop-floor execution, MES integration, and global supply planning.',
      bullets: ['Real-time shop-floor MES synchronization.', 'Quality management and batch traceability.', 'Demand-driven MRP and inventory optimization.'],
      url: '/industries/manufacturing'
    },
    'ind-logistics': {
      title: 'Logistics & 24/7 Ops',
      img: '/static/images/content/Offshore-Center-580x400.jpg',
      desc: 'Warehouse management, route optimization, and continuous follow-the-sun operations.',
      bullets: ['Automated warehouse and fleet orchestration.', 'SLA-governed critical incident response workflows.', 'Dedicated 24/7/365 global delivery centers.'],
      url: '/industries/logistics'
    },
    'ind-education': {
      title: 'Education & SAP LMS',
      img: '/static/images/content/Education.jpg',
      desc: 'Education as a Service in SAP, enterprise Learning Management Solutions, and campus analytics.',
      bullets: ['Modern student lifecycle and LMS architecture.', 'Unified faculty, finance, and grants reporting.', 'Scalable cloud delivery for multi-campus institutions.'],
      url: '/industries/education'
    },
    'ind-textile': {
      title: 'Textile & Apparel',
      img: '/static/images/content/Textile-and-Apparel.jpg',
      desc: 'Integrated pre-configured SAP solutions covering spinning, weaving, garmenting, and apparel retail.',
      bullets: ['Fiber-to-fashion production and BOM management.', 'Export compliance and multi-currency trade.', 'Omnichannel retail inventory visibility.'],
      url: '/industries/textile-apparel'
    }
  };

  const showDetail = (key) => {
    const data = INLINE_DATA[key];
    if (!data || !cardTitle) return;
    cardImg.src = data.img;
    cardImg.alt = data.title;
    cardTitle.textContent = data.title;
    cardDesc.textContent = data.desc;
    cardBullets.innerHTML = data.bullets.map((b) => `<li>${b}</li>`).join('');
    cardLink.href = data.url;
    if (cardWrap) cardWrap.hidden = false;
  };

  if (cardClose && cardWrap) {
    cardClose.addEventListener('click', () => {
      cardWrap.hidden = true;
      document.querySelectorAll('[data-inline-node]').forEach((el) => el.classList.remove('is-active'));
    });
  }

  const switchTree = (mode) => {
    const isInd = mode === 'industries';
    tabs.forEach((t) => {
      const active = t.getAttribute('data-tree-switch') === mode;
      t.classList.toggle('is-active', active);
      t.setAttribute('aria-selected', active ? 'true' : 'false');
    });

    if (isInd) {
      sapPanel.hidden = true;
      indPanel.hidden = false;
      eyebrowEl.textContent = 'INDUSTRY VERTICALS';
      titleEl.textContent = 'Industry architecture.';
      subtitleEl.textContent = 'Explore tailored enterprise architectures across regulated, industrial, and global service sectors.';
      rootPillEl.textContent = 'Industry verticals';
      if (cardWrap) cardWrap.hidden = true;
      indPanel.querySelectorAll('.sap-tree-item').forEach((el) => el.classList.remove('is-active'));
    } else {
      sapPanel.hidden = false;
      indPanel.hidden = true;
      eyebrowEl.textContent = 'SAP PRACTICE';
      titleEl.textContent = 'SAP architecture.';
      subtitleEl.textContent = 'Explore the path from modernization and Clean Core design to integration and operations.';
      rootPillEl.textContent = 'SAP architecture';
      if (cardWrap) cardWrap.hidden = true;
      sapPanel.querySelectorAll('.sap-tree-item').forEach((el) => el.classList.remove('is-active'));
    }
  };

  tabs.forEach((tab) => {
    tab.addEventListener('click', () => switchTree(tab.getAttribute('data-tree-switch')));
  });

  document.querySelectorAll('[data-inline-node]').forEach((btn) => {
    btn.addEventListener('click', () => {
      const panel = btn.closest('.sap-tree-columns');
      if (panel) {
        panel.querySelectorAll('.sap-tree-item').forEach((el) => el.classList.remove('is-active'));
      }
      btn.classList.add('is-active');
      showDetail(btn.getAttribute('data-inline-node'));
    });
  });

  // Header links with data-tree-tab switch the tree AND close any open mega-menu
  document.querySelectorAll('[data-tree-tab]').forEach((link) => {
    link.addEventListener('click', () => {
      switchTree(link.getAttribute('data-tree-tab'));
      document.querySelectorAll('.nav-item').forEach((item) => {
        item.classList.remove('menu-open', 'menu-locked', 'hover-active');
      });
    });
  });

  document.querySelectorAll('.site-header a[href^="/#"]').forEach((link) => {
    link.addEventListener('click', () => {
      document.querySelectorAll('.nav-item').forEach((item) => {
        item.classList.remove('menu-open', 'menu-locked', 'hover-active');
      });
    });
  });
}


/**
 * 12. Cinematic Real-World 3D Earth + Live Transmitting Data Network
 * Renders a photorealistic WebGL 3D Earth sphere (using earth-realistic-texture.jpg)
 * blended directly into the section background (no box), synced 1:1 with
 * great-circle data arcs, transmitting packets, and 3D branch logo badges.
 */
function initGlobalNetworkGlobe() {
  const glCanvas = document.getElementById('global-earth-webgl');
  const canvas = document.getElementById('global-globe-canvas');
  const stage = document.getElementById('global-network-stage');
  if (!canvas || !stage) return;

  const ctx = canvas.getContext('2d');
  if (!ctx) return;

  const telemetryEl = document.getElementById('globe-telemetry-readout');
  const branchPills = document.querySelectorAll('[data-globe-branch]');
  let reduced = window.matchMedia('(prefers-reduced-motion: reduce)').matches;
  onReducedMotionChange((isReduced) => {
    reduced = isReduced;
    if (typeof draw === 'function') {
      if (isVisible && !document.hidden && !rafId) {
        rafId = requestAnimationFrame(draw);
      }
    }
  });

  const logoImg = new Image();
  logoImg.src = '/static/images/sumeru/SUMERU_New-mobile.png';

  const BRANCHES = [
    { id: 'us', label: 'United States (HQ)', lat: 38.5, lon: -95.0, color: '#8CE04B', badgeDx: 14, badgeDy: 8, telemetry: 'TX: US-HQ <-> CA / UK / IN · MAIN GOVERNANCE MESH' },
    { id: 'ca', label: 'Canada', lat: 56.1, lon: -106.3, color: '#38BDF8', badgeDx: -150, badgeDy: -26, telemetry: 'TX: CANADA <-> US-HQ / UK · NORTH AMERICA DATA BRIDGE' },
    { id: 'uk', label: 'United Kingdom', lat: 53.5, lon: -2.0, color: '#8CE04B', badgeDx: 14, badgeDy: -22, telemetry: 'TX: UNITED KINGDOM <-> US-HQ / IN · TRANSATLANTIC CLEAN CORE LINK' },
    { id: 'in', label: 'India (ODC)', lat: 20.5, lon: 78.9, color: '#38BDF8', badgeDx: 14, badgeDy: 4, telemetry: 'TX: INDIA (ODC) <-> UK / US-HQ · 24/7 FOLLOW-THE-SUN' }
  ];

  const LINKS = [
    [0, 1],
    [0, 2],
    [1, 2],
    [2, 3],
    [0, 3]
  ];

  // --- WebGL Photorealistic 3D Earth Setup ---
  let gl = null;
  let glProgram = null;
  let glTexReady = false;
  let uGlRes = null, uGlYaw = null, uGlPitch = null, uGlTime = null, uGlRadius = null;

  if (glCanvas) {
    gl = glCanvas.getContext('webgl', { alpha: true, antialias: true, premultipliedAlpha: false });
  }

  if (gl) {
    const vsSrc = `
      attribute vec2 a_pos;
      varying vec2 v_px;
      void main() {
        v_px = a_pos;
        gl_Position = vec4(a_pos, 0.0, 1.0);
      }
    `;
    const fsSrc = `
      precision highp float;
      uniform sampler2D u_earth;
      uniform vec2 u_res;
      uniform float u_yaw;
      uniform float u_pitch;
      uniform float u_time;
      uniform float u_radius;
      varying vec2 v_px;

      void main() {
        vec2 center = u_res * 0.5;
        vec2 frag = (v_px * 0.5 + 0.5) * u_res;
        vec2 d = (frag - center) / u_radius;
        float r2 = dot(d, d);

        // Soft outer atmospheric blue-emerald halo outside sphere
        if (r2 > 1.0) {
          float dist = sqrt(r2);
          float halo = exp(-(dist - 1.0) * 6.5) * 0.55;
          gl_FragColor = vec4(0.18, 0.62, 0.92, halo);
          return;
        }

        // Exact 3D sphere normal matching 2D projection
        float z1 = sqrt(max(0.0, 1.0 - r2));
        float x0 = d.x;
        float y1 = d.y;

        // Inverse pitch rotation around X axis
        float cosP = cos(u_pitch);
        float sinP = sin(u_pitch);
        float y0 = y1 * cosP + z1 * sinP;
        float z0 = -y1 * sinP + z1 * cosP;

        // Convert 3D point to lat/lon & apply yaw
        float lat = asin(clamp(y0, -1.0, 1.0));
        float lon = atan(x0, z0) - u_yaw;

        // Equirectangular UV (lon in [-pi, pi], lat in [-pi/2, pi/2])
        float u = fract(lon / 6.28318530718 + 0.5);
        float v = 0.5 - lat / 3.14159265359;

        vec3 texColor = texture2D(u_earth, vec2(u, v)).rgb;

        // Cinematic directional sunlight + vibrant natural ocean/forest colors
        vec3 normal = normalize(vec3(x0, y1, z1));
        vec3 sunDir = normalize(vec3(-0.35, 0.30, 0.88));
        float diff = max(dot(normal, sunDir), 0.25);
        float rim = pow(1.0 - z1, 2.6);

        vec3 lit = texColor * (0.68 + diff * 0.62);
        lit += vec3(0.14, 0.58, 0.94) * rim * 0.65;

        // Smooth edge anti-aliasing
        float edge = smoothstep(1.0, 0.985, r2);
        gl_FragColor = vec4(lit, edge);
      }
    `;

    const compile = (type, src) => {
      const s = gl.createShader(type);
      gl.shaderSource(s, src);
      gl.compileShader(s);
      return gl.getShaderParameter(s, gl.COMPILE_STATUS) ? s : null;
    };

    const vs = compile(gl.VERTEX_SHADER, vsSrc);
    const fs = compile(gl.FRAGMENT_SHADER, fsSrc);
    if (vs && fs) {
      glProgram = gl.createProgram();
      gl.attachShader(glProgram, vs);
      gl.attachShader(glProgram, fs);
      gl.linkProgram(glProgram);
      if (gl.getProgramParameter(glProgram, gl.LINK_STATUS)) {
        gl.useProgram(glProgram);
        const buf = gl.createBuffer();
        gl.bindBuffer(gl.ARRAY_BUFFER, buf);
        gl.bufferData(gl.ARRAY_BUFFER, new Float32Array([-1,-1, 1,-1, -1,1, 1,1]), gl.STATIC_DRAW);
        const loc = gl.getAttribLocation(glProgram, 'a_pos');
        gl.enableVertexAttribArray(loc);
        gl.vertexAttribPointer(loc, 2, gl.FLOAT, false, 0, 0);

        uGlRes = gl.getUniformLocation(glProgram, 'u_res');
        uGlYaw = gl.getUniformLocation(glProgram, 'u_yaw');
        uGlPitch = gl.getUniformLocation(glProgram, 'u_pitch');
        uGlTime = gl.getUniformLocation(glProgram, 'u_time');
        uGlRadius = gl.getUniformLocation(glProgram, 'u_radius');

        const tex = gl.createTexture();
        const earthImg = new Image();
        earthImg.onload = () => {
          // Resample onto a power-of-two 1024x512 canvas for fast GPU upload + WebGL1 gl.REPEAT
          const potCanvas = document.createElement('canvas');
          potCanvas.width = 1024;
          potCanvas.height = 512;
          const pCtx = potCanvas.getContext('2d');
          pCtx.drawImage(earthImg, 0, 0, 1024, 512);

          gl.bindTexture(gl.TEXTURE_2D, tex);
          gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_WRAP_S, gl.REPEAT);
          gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_WRAP_T, gl.CLAMP_TO_EDGE);
          gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_MIN_FILTER, gl.LINEAR);
          gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_MAG_FILTER, gl.LINEAR);
          gl.texImage2D(gl.TEXTURE_2D, 0, gl.RGBA, gl.RGBA, gl.UNSIGNED_BYTE, potCanvas);
          glTexReady = true;
        };
        earthImg.src = '/static/images/content/earth-realistic-texture.jpg?v=20261130-7';
      }
    }
  }

  let yaw = 0.72;
  let pitch = 0.34;
  let targetYaw = null;
  let targetPitch = null;
  let activeBranchIdx = 0;
  let isDragging = false;
  let lastX = 0;
  let lastY = 0;
  let isVisible = true;
  let rafId = null;

  const resize = () => {
    const dpr = Math.min(window.devicePixelRatio || 1, 2);
    const rect = canvas.getBoundingClientRect();
    const w = Math.max(1, Math.floor(rect.width * dpr));
    const h = Math.max(1, Math.floor(rect.height * dpr));
    canvas.width = w;
    canvas.height = h;
    if (glCanvas && gl) {
      glCanvas.width = w;
      glCanvas.height = h;
      gl.viewport(0, 0, w, h);
    }
  };
  resize();
  window.addEventListener('resize', resize, { passive: true });

  const toRad = (deg) => (deg * Math.PI) / 180;

  function project(latDeg, lonDeg, cx, cy, R, altitude = 1.0) {
    const lat = toRad(latDeg);
    const lon = toRad(lonDeg) + yaw;
    const cosLat = Math.cos(lat);
    const x0 = cosLat * Math.sin(lon);
    const y0 = Math.sin(lat);
    const z0 = cosLat * Math.cos(lon);

    const cosP = Math.cos(pitch);
    const sinP = Math.sin(pitch);
    const y1 = y0 * cosP - z0 * sinP;
    const z1 = y0 * sinP + z0 * cosP;

    return {
      x: cx + x0 * R * altitude,
      y: cy - y1 * R * altitude,
      z: z1
    };
  }

  function focusBranch(id) {
    const idx = BRANCHES.findIndex((b) => b.id === id);
    if (idx === -1) return;
    activeBranchIdx = idx;
    const b = BRANCHES[idx];
    targetYaw = -toRad(b.lon);
    targetPitch = toRad(b.lat) * 0.65;

    branchPills.forEach((pill) => {
      pill.classList.toggle('is-active', pill.getAttribute('data-globe-branch') === id);
    });
    if (telemetryEl) telemetryEl.textContent = b.telemetry;
  }

  branchPills.forEach((pill) => {
    pill.addEventListener('click', () => {
      focusBranch(pill.getAttribute('data-globe-branch'));
    });
  });

  canvas.addEventListener('mousedown', (e) => {
    isDragging = true;
    targetYaw = null;
    targetPitch = null;
    lastX = e.clientX;
    lastY = e.clientY;
  });

  window.addEventListener('mousemove', (e) => {
    if (!isDragging) return;
    const dx = e.clientX - lastX;
    const dy = e.clientY - lastY;
    yaw += dx * 0.006;
    pitch = Math.max(-0.85, Math.min(0.85, pitch + dy * 0.006));
    lastX = e.clientX;
    lastY = e.clientY;
  });

  window.addEventListener('mouseup', () => { isDragging = false; });

  const obs = new IntersectionObserver((entries) => {
    isVisible = entries[0].isIntersecting;
    if (isVisible && !rafId) rafId = requestAnimationFrame(draw);
  }, { threshold: 0.05 });
  obs.observe(stage);

  function draw(now) {
    if (!isVisible || document.hidden) {
      rafId = null;
      return;
    }

    const t = now * 0.001;
    const w = canvas.width;
    const h = canvas.height;
    const cx = w * 0.5;
    const cy = h * 0.5;
    const R = Math.min(w, h) * 0.455;

    if (!isDragging) {
      if (targetYaw !== null) {
        let diffY = targetYaw - yaw;
        while (diffY > Math.PI) diffY -= Math.PI * 2;
        while (diffY < -Math.PI) diffY += Math.PI * 2;
        yaw += diffY * 0.06;
        pitch += (targetPitch - pitch) * 0.06;
        if (Math.abs(diffY) < 0.01) targetYaw = null;
      } else if (!reduced) {
        // Decrement yaw so the front Earth surface rotates smoothly to the LEFT
        // while keeping WebGL texture and 2D geographic markers/arcs anchored.
        yaw -= 0.0022;
      }
    }

    // 1. Render Photorealistic 3D WebGL Earth
    if (gl && glProgram && glTexReady) {
      gl.clearColor(0, 0, 0, 0);
      gl.clear(gl.COLOR_BUFFER_BIT);
      gl.uniform2f(uGlRes, w, h);
      gl.uniform1f(uGlYaw, yaw);
      gl.uniform1f(uGlPitch, pitch);
      gl.uniform1f(uGlTime, t);
      gl.uniform1f(uGlRadius, R);
      gl.drawArrays(gl.TRIANGLE_STRIP, 0, 4);
    }

    // 2. Render 2D Great-Circle Data Links, Packets & 3D Branch Badges
    ctx.clearRect(0, 0, w, h);

    // Exact sphere-limb occlusion: hide points behind the opaque Earth sphere
    const isArcVisible = (p) => {
      if (p.z >= 0) return true;
      const dx = (p.x - cx) / R;
      const dy = (p.y - cy) / R;
      return (dx * dx + dy * dy) > 1.0;
    };

    LINKS.forEach(([iA, iB], linkIdx) => {
      const a = BRANCHES[iA];
      const b = BRANCHES[iB];
      const isHighlighted = iA === activeBranchIdx || iB === activeBranchIdx;

      const steps = 28;
      const pts = [];
      for (let s = 0; s <= steps; s++) {
        const u = s / steps;
        const lat = a.lat + (b.lat - a.lat) * u;
        let dLon = b.lon - a.lon;
        if (dLon > 180) dLon -= 360;
        if (dLon < -180) dLon += 360;
        const lon = a.lon + dLon * u;
        const arcAlt = 1.0 + Math.sin(u * Math.PI) * 0.16;
        pts.push(project(lat, lon, cx, cy, R, arcAlt));
      }

      ctx.beginPath();
      let drawing = false;
      pts.forEach((p) => {
        if (isArcVisible(p)) {
          if (!drawing) { ctx.moveTo(p.x, p.y); drawing = true; }
          else ctx.lineTo(p.x, p.y);
        } else {
          drawing = false;
        }
      });
      ctx.strokeStyle = isHighlighted ? 'rgba(77, 154, 32, 0.90)' : 'rgba(31, 129, 194, 0.55)';
      ctx.lineWidth = isHighlighted ? 2.4 : 1.5;
      ctx.stroke();

      if (!reduced) {
        for (let dir = 0; dir < 2; dir++) {
          const speed = 0.28 + linkIdx * 0.04;
          const phase = (t * speed + linkIdx * 0.23 + dir * 0.5) % 1;
          const u = dir === 0 ? phase : 1 - phase;
          const idx = Math.min(steps - 1, Math.floor(u * steps));
          const p = pts[idx];
          if (p && isArcVisible(p)) {
            ctx.beginPath();
            ctx.arc(p.x, p.y, isHighlighted ? 5 : 3.5, 0, Math.PI * 2);
            ctx.fillStyle = dir === 0 ? '#5AA127' : '#1F81C2';
            ctx.shadowColor = dir === 0 ? '#5AA127' : '#1F81C2';
            ctx.shadowBlur = 10;
            ctx.fill();
            ctx.shadowBlur = 0;
          }
        }
      }
    });

    BRANCHES.forEach((b, idx) => {
      const p = project(b.lat, b.lon, cx, cy, R, 1.01);
      // Strict front-hemisphere occlusion for surface markers and badges
      if (p.z < 0.02) return;

      const isActive = idx === activeBranchIdx;
      const pulse = reduced ? 0 : (t * 1.4 + idx * 0.4) % 1;

      ctx.beginPath();
      ctx.arc(p.x, p.y, 7 + pulse * 18, 0, Math.PI * 2);
      ctx.strokeStyle = `rgba(77, 154, 32, ${(1 - pulse) * 0.78})`;
      ctx.lineWidth = 1.8;
      ctx.stroke();

      ctx.beginPath();
      ctx.arc(p.x, p.y, isActive ? 7.5 : 5.5, 0, Math.PI * 2);
      ctx.fillStyle = b.color === '#8CE04B' ? '#5AA127' : '#1F81C2';
      ctx.fill();
      ctx.strokeStyle = '#FFFFFF';
      ctx.lineWidth = 2;
      ctx.stroke();

      const badgeX = p.x + (b.badgeDx || 14);
      const badgeY = p.y + (b.badgeDy || -16);
      const isDark = document.documentElement.getAttribute('data-theme') === 'dark';
      ctx.fillStyle = isActive
        ? (isDark ? 'rgba(15, 34, 58, 0.96)' : 'rgba(255, 255, 255, 0.96)')
        : (isDark ? 'rgba(11, 25, 44, 0.90)' : 'rgba(248, 252, 255, 0.92)');
      ctx.strokeStyle = isActive ? '#69B531' : (isDark ? 'rgba(88, 180, 242, 0.65)' : 'rgba(31, 129, 194, 0.55)');
      ctx.lineWidth = 1.4;
      ctx.beginPath();
      ctx.roundRect(badgeX, badgeY, 138, 28, 8);
      ctx.fill();
      ctx.stroke();

      if (logoImg.complete && logoImg.naturalWidth > 0) {
        ctx.drawImage(logoImg, badgeX + 6, badgeY + 5, 18, 18);
      }

      ctx.fillStyle = isDark ? '#F1F5F9' : '#0B2545';
      ctx.font = '700 11px "Plus Jakarta Sans", sans-serif';
      ctx.fillText(b.label, badgeX + 28, badgeY + 18);
    });

    rafId = requestAnimationFrame(draw);
  }

  rafId = requestAnimationFrame(draw);
}


/**
 * 13. Live SAP Clean Core & Enterprise Architecture Hero Canvas
 * Renders orbiting SAP Clean Core rings, modular SAP BTP / S/4HANA / Joule nodes,
 * flowing data packets, and a smooth mouse gravitational attraction field.
 */
function initHeroSapCanvas() {
  const canvas = document.getElementById('hero-sap-canvas');
  const hero = document.querySelector('.hero-corporate');
  if (!canvas || !hero) return;

  const ctx = canvas.getContext('2d');
  if (!ctx) return;

  let reduced = window.matchMedia('(prefers-reduced-motion: reduce)').matches;

  const MODULES = [
    // Single clean orbit, 60° apart, identical slow speed -> mathematically zero collisions across 360°
    { label: 'S/4HANA Core', angle: 0, orbit: 1, speed: 0.08, color: '#0064D9' },
    { label: 'Clean Core', angle: Math.PI / 3, orbit: 1, speed: 0.08, color: '#2E8B17' },
    { label: 'SAP BTP', angle: (Math.PI * 2) / 3, orbit: 1, speed: 0.08, color: '#0284C7' },
    { label: 'RISE with SAP', angle: Math.PI, orbit: 1, speed: 0.08, color: '#0F766E' },
    { label: 'SAP Cloud ALM', angle: (Math.PI * 4) / 3, orbit: 1, speed: 0.08, color: '#4F46E5' },
    { label: 'SAP Joule AI', angle: (Math.PI * 5) / 3, orbit: 1, speed: 0.08, color: '#C2590A' }
  ];

  // Ambient data-grid particles
  const PARTICLE_COLORS = ['#0070F2', '#3FA719', '#0097E6', '#00A896', '#5B4FE9', '#E67E22'];
  const PARTICLES = Array.from({ length: 42 }, (_, i) => ({
    x: (i * 0.173) % 1,
    y: (i * 0.291) % 1,
    vx: ((i % 2 === 0 ? 1 : -1) * (0.00018 + (i % 5) * 0.00005)),
    vy: ((i % 3 === 0 ? 1 : -1) * (0.00012 + (i % 4) * 0.00004)),
    r: 2.2 + (i % 3) * 0.9,
    color: PARTICLE_COLORS[i % PARTICLE_COLORS.length]
  }));

  const mouse = { x: 0.72, y: 0.48, targetX: 0.72, targetY: 0.48, active: 0, targetActive: 0 };
  let isVisible = true;
  let rafId = null;
  let cssW = 1;
  let cssH = 1;

  const resize = () => {
    const dpr = Math.min(window.devicePixelRatio || 1, 2);
    const rect = canvas.getBoundingClientRect();
    cssW = Math.max(1, rect.width);
    cssH = Math.max(1, rect.height);
    canvas.width = Math.max(1, Math.floor(cssW * dpr));
    canvas.height = Math.max(1, Math.floor(cssH * dpr));
    ctx.setTransform(dpr, 0, 0, dpr, 0, 0);
    if (window.innerWidth <= 960) {
      ctx.clearRect(0, 0, cssW, cssH);
    } else if (reduced) {
      render(performance.now());
    } else if (isVisible && !rafId) {
      rafId = requestAnimationFrame(render);
    }
  };
  resize();
  window.addEventListener('resize', resize, { passive: true });

  hero.addEventListener('mousemove', (e) => {
    const rect = hero.getBoundingClientRect();
    mouse.targetX = (e.clientX - rect.left) / rect.width;
    mouse.targetY = (e.clientY - rect.top) / rect.height;
    mouse.targetActive = 1;
  }, { passive: true });

  hero.addEventListener('mouseleave', () => {
    mouse.targetActive = 0;
  }, { passive: true });

  const obs = new IntersectionObserver((entries) => {
    isVisible = entries[0].isIntersecting;
    if (isVisible && !rafId && !reduced) rafId = requestAnimationFrame(render);
  }, { threshold: 0.02 });
  obs.observe(hero);

  onReducedMotionChange((isReduced) => {
    reduced = isReduced;
    if (rafId) {
      cancelAnimationFrame(rafId);
      rafId = null;
    }
    if (window.innerWidth <= 960) {
      ctx.clearRect(0, 0, cssW, cssH);
      return;
    }
    if (reduced) {
      // Immediately draw a single crisp static reduced-motion frame
      render(performance.now());
    } else if (isVisible && !document.hidden) {
      rafId = requestAnimationFrame(render);
    }
  });

  window.addEventListener('sumeru-theme-change', () => {
    if (window.innerWidth > 960) {
      render(performance.now());
    }
  });

  function render(now) {
    if (!isVisible || document.hidden || window.innerWidth <= 960) {
      if (window.innerWidth <= 960) {
        ctx.clearRect(0, 0, cssW, cssH);
      }
      rafId = null;
      return;
    }

    const t = reduced ? 0 : now * 0.001;
    const w = cssW;
    const h = cssH;
    // Right-hand visual zone kept strictly clear of hero headline/copy/buttons
    const minLeftX = Math.max(w * 0.47, 480);
    const zoneW = Math.max(200, w - minLeftX - 18);
    const hubX = minLeftX + zoneW * 0.50;

    // Sizing in true CSS logical pixels (works cleanly even on short 1024x576 viewports)
    const compact = w < 1160 || h < 640;
    const labelFont = compact ? '800 12.5px "Plus Jakarta Sans", sans-serif' : '800 13.5px "Plus Jakarta Sans", sans-serif';
    const pillH = compact ? 34 : 38;
    const hubR = compact ? 38 : 44;
    const padX = 14;

    ctx.font = labelFont;
    const maxPillHalfW = Math.max(...MODULES.map((m) => (ctx.measureText(m.label).width + padX * 2) * 0.5));
    const rx = Math.max(105, zoneW * 0.50 - maxPillHalfW - 8);
    const visibleH = Math.min(h, Math.max(360, window.innerHeight - 58));
    const ry = Math.max(105, visibleH * 0.50 - pillH * 0.5 - 28);
    const hubY = Math.min(h * 0.50, visibleH * 0.50);

    mouse.x += (mouse.targetX - mouse.x) * 0.08;
    mouse.y += (mouse.targetY - mouse.y) * 0.08;
    mouse.active += (mouse.targetActive - mouse.active) * 0.06;

    const mx = mouse.x * w;
    const my = mouse.y * h;

    ctx.clearRect(0, 0, w, h);

    // 1. Subtle architectural grid with gentle cursor gravity
    ctx.strokeStyle = 'rgba(0, 100, 217, 0.09)';
    ctx.lineWidth = 1;
    const step = 56;
    for (let gx = 0; gx < w; gx += step) {
      ctx.beginPath();
      for (let gy = 0; gy <= h; gy += 32) {
        const dx = mx - gx;
        const dy = my - gy;
        const dist = Math.hypot(dx, dy);
        const pull = mouse.active * Math.exp(-(dist * dist) / (200 * 200)) * 14;
        const px = gx + (dist > 1 ? (dx / dist) * pull : 0);
        const py = gy + (dist > 1 ? (dy / dist) * pull : 0);
        if (gy === 0) ctx.moveTo(px, py);
        else ctx.lineTo(px, py);
      }
      ctx.stroke();
    }

    // 2. Bright multi-color ambient particles
    PARTICLES.forEach((p) => {
      if (!reduced) {
        p.x = (p.x + p.vx + 1) % 1;
        p.y = (p.y + p.vy + 1) % 1;
      }
      let px = p.x * w;
      let py = p.y * h;
      const dx = mx - px;
      const dy = my - py;
      const dist = Math.hypot(dx, dy);
      if (dist < 220 && dist > 1) {
        const pull = mouse.active * (1 - dist / 220) * 20;
        px += (dx / dist) * pull;
        py += (dy / dist) * pull;
      }
      ctx.beginPath();
      ctx.arc(px, py, p.r, 0, Math.PI * 2);
      ctx.fillStyle = p.color;
      ctx.globalAlpha = 0.50;
      ctx.fill();
    });
    ctx.globalAlpha = 1;

    // 3. Clean elliptical SAP Clean Core orbit tracks
    ctx.beginPath();
    ctx.ellipse(hubX, hubY, rx, ry, 0, 0, Math.PI * 2);
    ctx.strokeStyle = 'rgba(0, 100, 217, 0.34)';
    ctx.lineWidth = 2;
    ctx.stroke();

    ctx.beginPath();
    ctx.ellipse(hubX, hubY, rx * 0.62, ry * 0.62, 0, 0, Math.PI * 2);
    ctx.strokeStyle = 'rgba(46, 139, 23, 0.32)';
    ctx.lineWidth = 1.6;
    ctx.setLineDash([7, 7]);
    ctx.stroke();
    ctx.setLineDash([]);

    // 4. Precompute exact non-overlapping positions on the shared ellipse (no edge clamping collisions)
    ctx.font = labelFont;
    const placed = MODULES.map((m, idx) => {
      const a = m.angle + t * m.speed;
      const nx = hubX + Math.cos(a) * rx;
      const ny = hubY + Math.sin(a) * ry;
      const tw = ctx.measureText(m.label).width + padX * 2;
      return { m, idx, nx, ny, tw };
    });

    // 5. Connector Links & Glowing Packets (drawn BELOW hub so SAP CORE stays crisp)
    placed.forEach(({ m, idx, nx, ny }) => {
      ctx.beginPath();
      ctx.moveTo(hubX, hubY);
      ctx.lineTo(nx, ny);
      ctx.strokeStyle = m.color;
      ctx.globalAlpha = 0.42;
      ctx.lineWidth = 2.2;
      ctx.stroke();
      ctx.globalAlpha = 1;

      if (!reduced) {
        const u = (t * 0.42 + idx * 0.17) % 1;
        const px = hubX + (nx - hubX) * u;
        const py = hubY + (ny - hubY) * u;
        ctx.beginPath();
        ctx.arc(px, py, 5, 0, Math.PI * 2);
        ctx.fillStyle = m.color;
        ctx.shadowColor = m.color;
        ctx.shadowBlur = 10;
        ctx.fill();
        ctx.shadowBlur = 0;
      }
    });

    // 6. Central SAP Clean Core Emblem Glow, Radar Pulse & Solid Hub Circle
    const coreGlow = ctx.createRadialGradient(hubX, hubY, 10, hubX, hubY, hubR * 2.2);
    coreGlow.addColorStop(0, 'rgba(0, 100, 217, 0.28)');
    coreGlow.addColorStop(0.55, 'rgba(46, 139, 23, 0.18)');
    coreGlow.addColorStop(1, 'rgba(225, 250, 234, 0)');
    ctx.fillStyle = coreGlow;
    ctx.beginPath();
    ctx.arc(hubX, hubY, hubR * 2.2, 0, Math.PI * 2);
    ctx.fill();

    if (!reduced) {
      [0, 0.5].forEach((offset, idx) => {
        const pulsePhase = (t * 0.45 + offset) % 1;
        ctx.beginPath();
        ctx.arc(hubX, hubY, hubR + pulsePhase * 52, 0, Math.PI * 2);
        ctx.strokeStyle = idx === 0
          ? `rgba(0, 100, 217, ${((1 - pulsePhase) * 0.45).toFixed(3)})`
          : `rgba(46, 139, 23, ${((1 - pulsePhase) * 0.40).toFixed(3)})`;
        ctx.lineWidth = 2.2;
        ctx.stroke();
      });
    }

    ctx.beginPath();
    ctx.arc(hubX, hubY, hubR, 0, Math.PI * 2);
    ctx.fillStyle = document.documentElement.getAttribute('data-theme') === 'dark' ? '#102A49' : '#0B2545';
    ctx.fill();
    ctx.strokeStyle = '#69B531';
    ctx.lineWidth = 3.5;
    ctx.stroke();

    ctx.fillStyle = '#FFFFFF';
    ctx.font = compact ? '800 11.5px "Plus Jakarta Sans", sans-serif' : '800 12.5px "Plus Jakarta Sans", sans-serif';
    ctx.textAlign = 'center';
    ctx.fillText('SAP CORE', hubX, hubY + 4.5);
    ctx.textAlign = 'left';

    // 7. Distinct Solid Brightly-Colored Module Badges with Crisp Bold White Text
    ctx.font = labelFont;
    placed.forEach(({ m, nx, ny, tw }) => {
      ctx.fillStyle = m.color;
      ctx.shadowColor = 'rgba(11, 37, 69, 0.18)';
      ctx.shadowBlur = 12;
      ctx.shadowOffsetY = 3;
      ctx.beginPath();
      ctx.roundRect(nx - tw * 0.5, ny - pillH * 0.5, tw, pillH, 10);
      ctx.fill();
      ctx.shadowBlur = 0;
      ctx.shadowOffsetY = 0;

      // Subtle crisp white rim for polish
      ctx.strokeStyle = 'rgba(255, 255, 255, 0.85)';
      ctx.lineWidth = 1.6;
      ctx.stroke();

      ctx.fillStyle = '#FFFFFF';
      ctx.textAlign = 'center';
      ctx.fillText(m.label, nx, ny + 4.5);
      ctx.textAlign = 'left';
    });

    if (!reduced) {
      rafId = requestAnimationFrame(render);
    } else {
      rafId = null;
    }
  }

  onReducedMotionChange((isReduced) => {
    reduced = isReduced;
    if (rafId) {
      cancelAnimationFrame(rafId);
      rafId = null;
    }
    if (reduced) {
      render(performance.now());
    } else if (!document.hidden) {
      rafId = requestAnimationFrame(render);
    }
  });

  rafId = requestAnimationFrame(render);
}


/**
 * 14. Continuous Full-Page SAP Clean Core & BTP Architecture Flow
 * Runs across the fixed viewport canvas from top to footer (except the
 * opaque 3D Earth Global Delivery section), reacting smoothly to scroll
 * depth and mouse gravitational attraction.
 */
function initSapFullPageFlow() {
  const canvas = document.getElementById('sap-ambient-flow-canvas');
  if (!canvas) return;
  const ctx = canvas.getContext('2d');
  if (!ctx) return;

  let reduced = window.matchMedia('(prefers-reduced-motion: reduce)').matches;

  const NODES = [
    { x: 0.12, y: 0.18, label: 'S/4HANA Core', depth: 0.12, color: '#0B63CE', fill: 'rgba(11, 99, 206, 0.18)' },
    { x: 0.86, y: 0.16, label: 'SAP BTP', depth: 0.18, color: '#0284C7', fill: 'rgba(2, 132, 199, 0.18)' },
    { x: 0.24, y: 0.44, label: 'Clean Core', depth: 0.14, color: '#4D9A20', fill: 'rgba(77, 154, 32, 0.20)' },
    { x: 0.76, y: 0.46, label: 'RISE with SAP', depth: 0.22, color: '#4F46E5', fill: 'rgba(79, 70, 229, 0.18)' },
    { x: 0.14, y: 0.74, label: 'Cloud ALM', depth: 0.16, color: '#0D9488', fill: 'rgba(13, 148, 136, 0.18)' },
    { x: 0.88, y: 0.78, label: 'Joule AI', depth: 0.20, color: '#D97706', fill: 'rgba(217, 119, 6, 0.18)' },
    { x: 0.50, y: 0.30, label: 'ABAP Cloud', depth: 0.10, color: '#7C3AED', fill: 'rgba(124, 58, 237, 0.18)' },
    { x: 0.52, y: 0.68, label: 'Datasphere', depth: 0.15, color: '#15803D', fill: 'rgba(21, 128, 61, 0.19)' },
    { x: 0.08, y: 0.50, label: 'SAP Signavio', depth: 0.17, color: '#0891B2', fill: 'rgba(8, 145, 178, 0.18)' },
    { x: 0.92, y: 0.50, label: 'OData / API', depth: 0.19, color: '#2563EB', fill: 'rgba(37, 99, 235, 0.18)' }
  ];

  const PIPELINES = [
    [0, 6], [6, 1], [0, 2], [2, 6], [6, 3], [1, 3],
    [2, 7], [7, 3], [2, 4], [4, 7], [7, 5], [3, 5],
    [0, 8], [8, 2], [1, 9], [9, 3], [9, 5]
  ];

  const mouse = { x: 0.5, y: 0.5, tx: 0.5, ty: 0.5, active: 0, tActive: 0 };
  let rafId = null;
  let cssW = 1;
  let cssH = 1;

  const resize = () => {
    const dpr = Math.min(window.devicePixelRatio || 1, 2);
    cssW = Math.max(1, window.innerWidth);
    cssH = Math.max(1, window.innerHeight);
    canvas.width = Math.max(1, Math.floor(cssW * dpr));
    canvas.height = Math.max(1, Math.floor(cssH * dpr));
    ctx.setTransform(dpr, 0, 0, dpr, 0, 0);
    if (reduced) {
      render(performance.now());
    }
  };
  resize();
  window.addEventListener('resize', resize, { passive: true });

  window.addEventListener('mousemove', (e) => {
    mouse.tx = e.clientX / Math.max(window.innerWidth, 1);
    mouse.ty = e.clientY / Math.max(window.innerHeight, 1);
    mouse.tActive = 1;
  }, { passive: true });

  window.addEventListener('mouseleave', () => {
    mouse.tActive = 0;
  }, { passive: true });

  function drawHex(x, y, r) {
    ctx.beginPath();
    for (let i = 0; i < 6; i++) {
      const a = (Math.PI / 3) * i - Math.PI / 6;
      const hx = x + Math.cos(a) * r;
      const hy = y + Math.sin(a) * r;
      if (i === 0) ctx.moveTo(hx, hy);
      else ctx.lineTo(hx, hy);
    }
    ctx.closePath();
  }

  function render(now) {
    if (document.hidden) {
      rafId = null;
      return;
    }

    const t = reduced ? 0 : now * 0.001;
    const w = cssW;
    const h = cssH;
    const scrollY = window.scrollY || 0;

    mouse.x += (mouse.tx - mouse.x) * 0.06;
    mouse.y += (mouse.ty - mouse.y) * 0.06;
    mouse.active += (mouse.tActive - mouse.active) * 0.05;

    const mx = mouse.x * w;
    const my = mouse.y * h;

    ctx.clearRect(0, 0, w, h);

    // Compute live node positions with scroll-linked wrap parallax & mouse gravity
    const pts = NODES.map((n, idx) => {
      const scrollShift = ((scrollY * n.depth) % (h * 1.15)) / h;
      let ny = ((n.y - scrollShift + 1.15) % 1.15) - 0.075;
      let nx = n.x + Math.sin(t * 0.35 + idx) * 0.014;
      let px = nx * w;
      let py = ny * h;

      const dx = mx - px;
      const dy = my - py;
      const dist = Math.hypot(dx, dy);
      if (dist < 240 && dist > 1) {
        const pull = mouse.active * (1 - dist / 240) * 20;
        px += (dx / dist) * pull;
        py += (dy / dist) * pull;
      }
      return { x: px, y: py, color: n.color, fill: n.fill, label: n.label };
    });

    // Draw Bezier SAP Data-Bus Pipelines & Vibrant Multi-Color Telemetry Packets
    PIPELINES.forEach(([iA, iB], pIdx) => {
      const a = pts[iA];
      const b = pts[iB];
      const cx = (a.x + b.x) * 0.5;
      const cy = (a.y + b.y) * 0.5 - 32;

      ctx.beginPath();
      ctx.moveTo(a.x, a.y);
      ctx.quadraticCurveTo(cx, cy, b.x, b.y);
      ctx.strokeStyle = a.color;
      ctx.globalAlpha = 0.45;
      ctx.lineWidth = 2.4;
      ctx.stroke();
      ctx.globalAlpha = 1;

      if (!reduced) {
        const u = (t * 0.28 + pIdx * 0.14) % 1;
        const inv = 1 - u;
        const px = inv * inv * a.x + 2 * inv * u * cx + u * u * b.x;
        const py = inv * inv * a.y + 2 * inv * u * cy + u * u * b.y;
        ctx.beginPath();
        ctx.arc(px, py, 5.5, 0, Math.PI * 2);
        ctx.fillStyle = b.color;
        ctx.shadowColor = b.color;
        ctx.shadowBlur = 12;
        ctx.fill();
        ctx.shadowBlur = 0;
      }
    });

    // Draw Hexagonal SAP Clean Core Nodes with Crisp Responsibility Colors
    pts.forEach((p) => {
      drawHex(p.x, p.y, 28);
      ctx.fillStyle = p.fill;
      ctx.fill();
      ctx.strokeStyle = p.color;
      ctx.globalAlpha = 0.95;
      ctx.lineWidth = 2.5;
      ctx.stroke();
      ctx.globalAlpha = 1;

      ctx.beginPath();
      ctx.arc(p.x, p.y, 5.5, 0, Math.PI * 2);
      ctx.fillStyle = p.color;
      ctx.fill();

      ctx.fillStyle = p.color;
      ctx.font = '800 12px "Plus Jakarta Sans", sans-serif';
      ctx.textAlign = 'center';
      ctx.fillText(p.label, p.x, p.y + 42);
      ctx.textAlign = 'left';
    });

    if (!reduced) {
      rafId = requestAnimationFrame(render);
    } else {
      rafId = null;
    }
  }

  onReducedMotionChange((isReduced) => {
    reduced = isReduced;
    if (rafId) {
      cancelAnimationFrame(rafId);
      rafId = null;
    }
    if (reduced) {
      render(performance.now());
    } else if (!document.hidden) {
      rafId = requestAnimationFrame(render);
    }
  });

  rafId = requestAnimationFrame(render);
}
