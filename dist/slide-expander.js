// Espande una .info-section a schermo intero rivelando un canvas a tutta
// pagina tramite clip-path: il contenuto resta fissato pixel-per-pixel
// nella sua posizione/dimensione originale (niente scale, niente scatti),
// come se la pagina fosse già a schermo intero e si stesse solo togliendo
// il "coperchio" che nascondeva l'overflow. Poi resta come overlay
// in-page oppure reindirizza a una pagina dedicata, a seconda della
// modalità scelta.
class SlideExpander {
    constructor(sections) {
        this.sections = sections;
        this.mode = 'overlay'; // 'overlay' | 'redirect'
        this.activeCanvas = null;
        this.activeClone = null;
        this.originalEl = null;
        this.init();
    }

    init() {
        this.backdrop = document.createElement('div');
        this.backdrop.className = 'expand-backdrop';
        this.backdrop.addEventListener('click', () => {
            if (this.mode === 'overlay') this.collapse();
        });
        document.body.appendChild(this.backdrop);

        this.closeBtn = document.createElement('button');
        this.closeBtn.className = 'expand-close';
        this.closeBtn.textContent = '✕ close';
        this.closeBtn.addEventListener('click', () => this.collapse());
        document.body.appendChild(this.closeBtn);

        this.buildModeToggle();

        this.sections.forEach((section) => {
            section.addEventListener('click', () => this.expand(section));
        });

        document.addEventListener('keydown', (e) => {
            if (e.key === 'Escape' && this.activeClone) this.collapse();
        });
    }

    buildModeToggle() {
        const toggle = document.createElement('div');
        toggle.className = 'mode-toggle';
        toggle.innerHTML = `
            <span class="mode-option active" data-mode="overlay">Overlay</span>
            <span class="mode-option" data-mode="redirect">Redirect</span>
        `;
        toggle.addEventListener('click', (e) => {
            const opt = e.target.closest('.mode-option');
            if (!opt) return;
            this.mode = opt.dataset.mode;
            toggle.querySelectorAll('.mode-option').forEach((o) => {
                o.classList.toggle('active', o === opt);
            });
        });
        document.body.appendChild(toggle);
    }

    clipPathFor(rect) {
        const top = Math.max(rect.top, 0);
        const left = Math.max(rect.left, 0);
        const right = Math.max(window.innerWidth - rect.right, 0);
        const bottom = Math.max(window.innerHeight - rect.bottom, 0);
        return `inset(${top}px ${right}px ${bottom}px ${left}px)`;
    }

    expand(section) {
        if (this.activeCanvas) return;

        // Ignora l'eventuale translateY(-2px) dell'hover: la rect va misurata
        // nella posizione di riposo, altrimenti il clone parte 2px più in alto
        // e "scatta" per allinearsi quando il collapse ricalcola la rect reale.
        const prevTransition = section.style.transition;
        const prevTransform = section.style.transform;
        section.style.transition = 'none';
        section.style.transform = 'none';
        const rect = section.getBoundingClientRect();
        section.style.transform = prevTransform;
        section.style.transition = prevTransition;

        const canvas = document.createElement('div');
        canvas.className = 'expand-canvas';
        canvas.style.transition = 'none';
        canvas.style.clipPath = this.clipPathFor(rect);

        const clone = section.cloneNode(true);
        clone.style.top = rect.top + 'px';
        clone.style.left = rect.left + 'px';
        clone.style.width = rect.width + 'px';
        clone.style.height = rect.height + 'px';

        canvas.appendChild(clone);
        document.body.appendChild(canvas);
        section.style.visibility = 'hidden';
        document.body.style.overflow = 'hidden';

        this.originalEl = section;
        this.activeCanvas = canvas;
        this.activeClone = clone;

        this.backdrop.classList.add('show');

        // forza il reflow prima di riattivare la transizione
        void canvas.offsetWidth;
        canvas.style.transition = '';

        requestAnimationFrame(() => {
            canvas.style.clipPath = 'inset(0px)';
        });

        const href = section.dataset.href;

        const onEnd = (e) => {
            if (e.propertyName !== 'clip-path') return;
            canvas.removeEventListener('transitionend', onEnd);
            if (this.mode === 'redirect' && href) {
                window.location.href = href;
            } else {
                this.closeBtn.classList.add('show');
            }
        };
        canvas.addEventListener('transitionend', onEnd);
    }

    collapse() {
        const canvas = this.activeCanvas;
        const section = this.originalEl;
        if (!canvas || !section) return;

        this.closeBtn.classList.remove('show');
        this.backdrop.classList.remove('show');

        const rect = section.getBoundingClientRect();
        canvas.style.clipPath = this.clipPathFor(rect);

        const onEnd = (e) => {
            if (e.propertyName !== 'clip-path') return;
            canvas.removeEventListener('transitionend', onEnd);
            canvas.remove();
            section.style.visibility = '';
            document.body.style.overflow = '';
            this.activeCanvas = null;
            this.activeClone = null;
            this.originalEl = null;
        };
        canvas.addEventListener('transitionend', onEnd);
    }
}
