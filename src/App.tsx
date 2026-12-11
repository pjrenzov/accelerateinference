import {
  createContext,
  useContext,
  useEffect,
  useRef,
  useState,
  type ReactNode,
} from "react";
import {
  motion,
  MotionConfig,
  useInView,
  useReducedMotion,
  useScroll,
  useTransform,
} from "motion/react";
import { AdaptationArt, ModelDrawing, ProcessorArt } from "./TechnicalArt";
import { CONTACT_HREF, PRODUCT_FAQS, VISION_CHAPTERS } from "./content";

import Profiler from "./Profiler";
import Chat from "./Chat";

type Page = "home" | "product" | "vision" | "chat" | "profiling";
const pathname = window.location.pathname
  .replace(/\/index\.html$/, "")
  .replace(/\/$/, "");
const page: Page =
  pathname === "/product"
    ? "product"
    : pathname === "/vision"
      ? "vision"
      : pathname === "/profiling" ? "profiling" : pathname === "/chat" ? "chat" : "home";
const MotionContext = createContext(false);
const EASE = [0.22, 1, 0.36, 1] as const;

function Arrow({ diagonal = false }: { diagonal?: boolean }) {
  return (
    <svg
      width="18"
      height="18"
      viewBox="0 0 24 24"
      fill="none"
      aria-hidden="true"
    >
      <path
        d={diagonal ? "M5 19 19 5M5 5h14v14" : "M4 12h16m-6-6 6 6-6 6"}
        stroke="currentColor"
        strokeWidth="1.5"
      />
    </svg>
  );
}
function Mark() {
  return (
    <svg viewBox="0 0 36 36" fill="none" aria-hidden="true">
      <path
        d="M4 28 17 6h6L10 28H4Zm13 0L30 6h2L19 28h-2Z"
        fill="currentColor"
      />
      <path d="M25 23h7v5h-10l3-5Z" fill="var(--accent)" />
    </svg>
  );
}
function Brand() {
  return (
    <a className="brand" href="/" aria-label="Accelerate Inference home">
      <Mark />
      <span>
        accelerate<span className="brand-light"> inference</span>
        <i>.</i>
      </span>
    </a>
  );
}
function Reveal({
  children,
  className = "",
  delay = 0,
}: {
  children: ReactNode;
  className?: string;
  delay?: number;
}) {
  const reduced = useContext(MotionContext);
  return (
    <motion.div
      className={className}
      initial={reduced ? false : { opacity: 0, y: 20 }}
      whileInView={{ opacity: 1, y: 0 }}
      animate={reduced ? { opacity: 1, y: 0 } : undefined}
      viewport={{ once: true, amount: 0.12 }}
      transition={{
        duration: reduced ? 0 : 0.8,
        ease: EASE,
        delay: reduced ? 0 : delay,
      }}
    >
      {children}
    </motion.div>
  );
}
function Eyebrow({ children }: { children: ReactNode }) {
  return (
    <div className="eyebrow">
      <span />
      {children}
    </div>
  );
}
function ButtonLink({
  children,
  href = CONTACT_HREF,
  secondary = false,
}: {
  children: ReactNode;
  href?: string;
  secondary?: boolean;
}) {
  return (
    <a className={`button-link${secondary ? " secondary" : ""}`} href={href}>
      {children}
      <Arrow diagonal />
    </a>
  );
}
function TextLink({ children, href }: { children: ReactNode; href: string }) {
  return (
    <a className="text-link" href={href}>
      {children}
      <Arrow />
    </a>
  );
}
function Navigation() {
  const [open, setOpen] = useState(false);
  useEffect(() => {
    if (!open) return;
    const escape = (e: KeyboardEvent) => {
      if (e.key === "Escape") {
        setOpen(false);
        document.getElementById("navigation-toggle")?.focus();
      }
    };
    document.addEventListener("keydown", escape);
    return () => document.removeEventListener("keydown", escape);
  }, [open]);
  const links = [
    ["/", "Home", "home"],
    ["/product/", "Product", "product"],
    ["/vision/", "Vision", "vision"],
    ["/chat/", "Chat", "chat"],
    ["/profiling/", "Profiling", "profiling"],
  ];
  return (
    <header className="site-header">
      <div className="header-inner wrap">
        <Brand />
        <nav className="desktop-nav" aria-label="Main navigation">
          {links.map(([href, label, id]) => (
            <a
              key={id}
              href={href}
              aria-current={page === id ? "page" : undefined}
            >
              {label}
            </a>
          ))}
        </nav>
        <div className="header-actions">
          <a href={CONTACT_HREF} className="header-cta">
            Bring your workload
            <Arrow diagonal />
          </a>
          <button
            id="navigation-toggle"
            className="navigation-toggle"
            aria-label={open ? "Close navigation" : "Open navigation"}
            aria-expanded={open}
            aria-controls="mobile-navigation"
            onClick={() => setOpen(!open)}
          >
            <span />
            <span />
          </button>
        </div>
        <nav
          id="mobile-navigation"
          className="mobile-navigation"
          aria-label="Mobile navigation"
          hidden={!open}
        >
          {links.map(([href, label, id]) => (
            <a
              key={id}
              href={href}
              aria-current={page === id ? "page" : undefined}
            >
              {label}
              <Arrow />
            </a>
          ))}
        </nav>
      </div>
    </header>
  );
}
function Closing({ product = false }: { product?: boolean }) {
  return (
    <section className="closing wrap">
      <Reveal>
        <Eyebrow>
          {product
            ? "YOUR NEXT MODEL STARTS HERE"
            : "BUILT FROM YOUR WORK. BUILT FOR YOUR FUTURE."}
        </Eyebrow>
        <div className="closing-row">
          <h2>
            {product ? "Bring your workload." : "Your workload."}
            <br />
            <span>{product ? "Make it yours." : "Your intelligence."}</span>
          </h2>
          <div>
            <p>
              Start with the model you use.
              <br />
              Build the one your business needs.
            </p>
            <ButtonLink>Talk to Paras</ButtonLink>
          </div>
        </div>
      </Reveal>
      <div className="closing-signature">
        <span>ADAPT. VALIDATE. VERSION. OWN.</span>
        <span>Paras Jadiya · CTO, XGaming</span>
      </div>
    </section>
  );
}
function Footer({
  reduced,
  onToggle,
  systemReduced,
}: {
  reduced: boolean;
  onToggle: () => void;
  systemReduced: boolean;
}) {
  return (
    <footer className="footer wrap">
      <div className="footer-main">
        <div>
          <Brand />
          <p>
            Adaptable intelligence.
            <br />
            Owned by the people who build with it.
          </p>
        </div>
        <nav aria-label="Footer navigation">
          <a href="/">Home</a>
          <a href="/product/">Product</a>
          <a href="/vision/">Vision</a>
          <a href="/chat/">Chat</a>
        </nav>
        <a className="footer-email" href="mailto:paras@xgaming.club">
          paras@xgaming.club
          <Arrow diagonal />
        </a>
      </div>
      <div className="footer-bottom">
        <span>© {new Date().getFullYear()} XGaming</span>
        <span>GENERAL CAPABILITY. SPECIFIC INTELLIGENCE.</span>
        <button
          className="motion-preference"
          aria-pressed={reduced}
          disabled={systemReduced}
          onClick={onToggle}
        >
          {systemReduced
            ? "Reduced motion enabled"
            : reduced
              ? "Motion reduced"
              : "Reduce motion"}
        </button>
      </div>
    </footer>
  );
}

function AdaptationStory() {
  const reduced = useContext(MotionContext);
  const [chapter, setChapter] = useState(0);
  const ref = useRef<HTMLElement>(null);
  useEffect(() => {
    const nodes = ref.current?.querySelectorAll<HTMLElement>("[data-chapter]");
    if (!nodes) return;
    const observer = new IntersectionObserver(
      (entries) => {
        entries.forEach((entry) => {
          if (entry.isIntersecting)
            setChapter(Number((entry.target as HTMLElement).dataset.chapter));
        });
      },
      { rootMargin: "-25% 0px -35% 0px" },
    );
    nodes.forEach((node) => observer.observe(node));
    return () => observer.disconnect();
  }, []);
  const active = useInView(ref);
  const { scrollYProgress } = useScroll({
    target: ref,
    offset: ["start start", "end end"],
  });
  const scaleY = useTransform(scrollYProgress, [0, 1], [0.05, 1]);
  return (
    <section
      className="adaptation-story wrap"
      ref={ref}
      aria-labelledby="adaptation-heading"
    >
      <div className="story-visual">
        <div className="story-art-heading">
          <span>THE ADAPTATION CYCLE</span>
          <span className="small-cross">+</span>
        </div>
        <AdaptationArt progress={chapter} reduced={reduced || !active} />
        <div className="story-progress">
          <motion.span style={{ scaleY: reduced ? 1 : scaleY }} />
        </div>
      </div>
      <div className="story-chapters">
        <article data-chapter="0">
          <Reveal>
            <span className="chapter-number">01 / THE STARTING POINT</span>
            <h2 id="adaptation-heading">
              The model knows
              <br />a little of everything.
              <br />
              <span>Your work is specific.</span>
            </h2>
            <p>
              General models open the door. Production asks for something more
              precise: dependable quality, predictable behaviour, and a cost
              that makes sense for your workload.
            </p>
          </Reveal>
        </article>
        <article data-chapter="1">
          <Reveal>
            <span className="chapter-number">02 / THE ADAPTATION</span>
            <h2>
              Every run carries
              <br />
              <span>the signal to improve.</span>
            </h2>
            <p>
              Your inputs, outputs, and feedback reveal what matters. We use
              that signal to distil general capability into a model that fits
              your work, while keeping your quality bar in place.
            </p>
          </Reveal>
        </article>
        <article data-chapter="2">
          <Reveal>
            <span className="chapter-number">03 / THE OUTCOME</span>
            <h2>
              Your experience.
              <br />
              Your advantage.
              <br />
              <span>Your model.</span>
            </h2>
            <p>
              As your workload evolves, so do its model versions. You keep the
              history, choose what runs, and own the adapted version. Download
              it, or let us host it.
            </p>
            <TextLink href="/product/">See how the product works</TextLink>
          </Reveal>
        </article>
      </div>
    </section>
  );
}
function Landing() {
  const reduced = useContext(MotionContext);
  return (
    <>
      <section className="home-hero wrap">
        <div className="hero-copy">
          <Eyebrow>ADAPTABLE ARTIFICIAL INTELLIGENCE</Eyebrow>
          <h1>
            AI that adapts.
            <br />
            AI that’s <span>yours.</span>
          </h1>
          <Reveal delay={0.12}>
            <p className="hero-lead">
              The more a model works for your business,
              <br className="desktop-break" /> the better it should fit.
            </p>
            <p className="hero-support">
              We turn your workload into efficient model versions that maintain
              your quality standards. Built from your data. Owned by you.
            </p>
            <div className="hero-actions">
              <ButtonLink>Bring your workload</ButtonLink>
              <TextLink href="/product/">Meet the product</TextLink>
            </div>
          </Reveal>
        </div>
        <ProcessorArt reduced={reduced} />
        <div className="hero-bottom">
          <span>GENERAL MODELS → SPECIFIC INTELLIGENCE</span>
          <a href="#the-shift">
            SCROLL TO EXPLORE <span>↓</span>
          </a>
        </div>
      </section>
      <section id="the-shift" className="thesis wrap">
        <Reveal className="thesis-grid">
          <Eyebrow>THE SHIFT TO PRODUCTION</Eyebrow>
          <div>
            <h2>
              Capability gets you started.
              <br />
              <span>Adaptation makes it yours.</span>
            </h2>
            <p>
              Your business has its own context, standards, and economics. AI
              should learn to work within them. As your models are used, their
              capabilities should become more relevant, more efficient, and more
              valuable to you.
            </p>
          </div>
        </Reveal>
      </section>
      <AdaptationStory />
      <section className="principles-section wrap">
        <Reveal className="section-intro">
          <Eyebrow>FOUR THINGS THAT BELONG TOGETHER</Eyebrow>
          <h2>
            Better fit.
            <br />
            <span>Without losing what matters.</span>
          </h2>
        </Reveal>
        <div className="principles-grid">
          {[
            [
              "01",
              "Quality stays the standard.",
              "Adaptation should preserve what your business depends on. Every candidate is evaluated against the quality bar for your workload.",
            ],
            [
              "02",
              "Efficiency comes from focus.",
              "A model shaped around a specific job needs less general-purpose overhead. We work to make that job more affordable to run.",
            ],
            [
              "03",
              "Privacy defines the boundary.",
              "You choose the workload and the data events to connect. Adaptation starts with a deliberate scope around your company’s data.",
            ],
            [
              "04",
              "The adapted version is yours.",
              "Your experience creates the value. Own the resulting model version, keep its history, and choose where it runs.",
            ],
          ].map(([number, title, body]) => (
            <Reveal className="principle" key={number}>
              <span>
                {number}
                <span>↗</span>
              </span>
              <h3>{title}</h3>
              <p>{body}</p>
            </Reveal>
          ))}
        </div>
        <div className="principles-foot">
          <span>INTELLIGENCE SHOULD COMPOUND FOR YOUR BUSINESS.</span>
          <TextLink href="/vision/">Read our vision</TextLink>
        </div>
      </section>
      <Closing />
    </>
  );
}

function IntegrationDiagram() {
  const reduced = useContext(MotionContext);
  const ref = useRef<HTMLDivElement>(null);
  const active = useInView(ref);
  return (
    <div
      className="integration-diagram"
      ref={ref}
      data-active={active && !reduced}
    >
      <div className="integration-end">
        <span className="diagram-icon">⌘</span>
        <strong>Your deployment repo</strong>
        <span>Existing model & workflow</span>
      </div>
      <div className="integration-wire">
        <i />
        <svg viewBox="0 0 160 30" fill="none" aria-hidden="true">
          <path d="M0 15h160" stroke="#485255" />
          <path
            className="signal-trace"
            d="M0 15h160"
            stroke="#ff643d"
            strokeWidth="1.5"
          />
        </svg>
      </div>
      <div className="integration-end plugin-end">
        <Mark />
        <strong>Our GPT plugin</strong>
        <span>Connects the integration</span>
      </div>
      <div className="integration-wire">
        <i />
        <svg viewBox="0 0 160 30" fill="none" aria-hidden="true">
          <path d="M0 15h160" stroke="#485255" />
          <path
            className="signal-trace trace-delay"
            d="M0 15h160"
            stroke="#ff643d"
            strokeWidth="1.5"
          />
        </svg>
      </div>
      <div className="integration-end">
        <span className="diagram-icon event-icon">≋</span>
        <strong>Your workload</strong>
        <span>Model name + data events</span>
      </div>
    </div>
  );
}
function DashboardPreview() {
  return (
    <figure className="dashboard-preview" aria-labelledby="dashboard-caption">
      <figcaption id="dashboard-caption">
        <span>YOUR WORKLOAD, IN ONE PLACE</span>
        <span>Illustrative product view</span>
      </figcaption>
      <div className="dashboard-window">
        <div className="dashboard-titlebar">
          <span>
            <Mark /> accelerate inference
          </span>
          <span>Workspace / Your company</span>
          <span className="workspace-avatar">YC</span>
        </div>
        <div className="dashboard-body">
          <aside className="dashboard-sidebar" aria-hidden="true">
            <span>WORKSPACE</span>
            <div>
              ▦<span>Overview</span>
            </div>
            <div className="selected">
              ≋<span>Workloads</span>
            </div>
            <div>
              ▱<span>Model versions</span>
            </div>
            <p>
              ONE WORKLOAD.
              <br />A HISTORY OF IMPROVEMENT.
            </p>
          </aside>
          <div className="dashboard-content">
            <div className="dashboard-heading">
              <div>
                <span className="micro-label">WORKLOAD / PRODUCT IMAGES</span>
                <h3>Product images</h3>
                <p>Your model. Your data. Your version history.</p>
              </div>
              <span className="connection-status">
                <i />
                Events connected
              </span>
            </div>
            <div className="dashboard-summary">
              <div>
                <span>Base model</span>
                <strong>Your generation model</strong>
                <small>Connected to this workload</small>
              </div>
              <div>
                <span>Signals</span>
                <strong>Inputs · Outputs · Feedback</strong>
                <small>Events you choose to share</small>
              </div>
              <div>
                <span>Latest model version</span>
                <strong>
                  v0.3 <i>Candidate</i>
                </strong>
                <small>Quality comparison available</small>
              </div>
            </div>
            <div className="dashboard-panels">
              <div className="signal-panel">
                <div className="panel-heading">
                  <strong>Workload signals</strong>
                  <span>Event stream</span>
                </div>
                <svg
                  viewBox="0 0 430 150"
                  fill="none"
                  role="img"
                  aria-label="Illustrative workload event stream over time"
                >
                  <defs>
                    <linearGradient
                      id="signal-fill"
                      x1="0"
                      y1="0"
                      x2="0"
                      y2="1"
                    >
                      <stop stopColor="#ff6b43" stopOpacity=".14" />
                      <stop offset="1" stopColor="#ff6b43" stopOpacity="0" />
                    </linearGradient>
                  </defs>
                  {[30, 65, 100, 135].map((y) => (
                    <path
                      key={y}
                      d={`M0 ${y}H430`}
                      stroke="#2c3336"
                      strokeDasharray="3 5"
                    />
                  ))}
                  <path
                    d="M0 123 18 120 27 123 41 91 56 113 70 86 87 94 106 46 119 69 130 53 148 85 163 45 176 74 191 36 205 66 224 53 242 84 259 43 271 54 290 27 303 50 321 39 339 65 356 31 373 46 389 17 404 37 430 25V150H0Z"
                    fill="url(#signal-fill)"
                  />
                  <path
                    d="M0 123 18 120 27 123 41 91 56 113 70 86 87 94 106 46 119 69 130 53 148 85 163 45 176 74 191 36 205 66 224 53 242 84 259 43 271 54 290 27 303 50 321 39 339 65 356 31 373 46 389 17 404 37 430 25"
                    stroke="#ff764e"
                    strokeWidth="1.5"
                  />
                </svg>
                <div className="chart-caption">
                  <span>WORKLOAD HISTORY</span>
                  <span>Inputs / outputs / feedback</span>
                </div>
              </div>
              <div className="versions-panel">
                <div className="panel-heading">
                  <strong>Model versions</strong>
                  <span>History</span>
                </div>
                {[
                  ["v0.3", "Workload adaptation", "In review"],
                  ["v0.2", "Validated version", "Available"],
                  ["v0.1", "Original model", "Baseline"],
                ].map(([version, title, state]) => (
                  <div className="version-row" key={version}>
                    <span className="version-node" />
                    <div>
                      <strong>
                        {version}
                        <span>{title}</span>
                      </strong>
                      <small>{state}</small>
                    </div>
                  </div>
                ))}
              </div>
            </div>
            <div className="dashboard-bottom">
              <span>
                Quality comparison → Optimisation report → Version history
              </span>
              <span>Your model is ready when you are. ↗</span>
            </div>
          </div>
        </div>
      </div>
    </figure>
  );
}
function Product() {
  return (
    <>
      <section className="page-hero product-hero wrap">
        <Reveal>
          <Eyebrow>THE PRODUCT</Eyebrow>
          <h1>
            Model optimisation.
            <br />
            <span>Built around your workload.</span>
          </h1>
          <div className="product-hero-bottom">
            <p>
              Add a workload. Tell GPT to connect it to your deployment repo.
              <br className="desktop-break" /> See the signals, the
              optimisations, and every model version.
            </p>
            <ButtonLink>Bring your workload</ButtonLink>
          </div>
        </Reveal>
        <div className="setup-strip">
          <span>
            <b>01</b>Add your workload
          </span>
          <Arrow />
          <span>
            <b>02</b>Let GPT integrate it
          </span>
          <Arrow />
          <span>
            <b>03</b>See it improve
          </span>
        </div>
      </section>
      <section className="connect-section wrap">
        <Reveal className="product-section-title">
          <span className="chapter-number">01 / CONNECT</span>
          <h2>
            A model name.
            <br />
            <span>
              Your data events.
              <br />
              That’s the integration.
            </span>
          </h2>
        </Reveal>
        <div className="connect-detail">
          <Reveal>
            <p className="section-lead">
              Add the workload you want to optimise. Our GPT plugin handles the
              integration in your deployment repository.
            </p>
            <p>
              It needs the model name and access to the data events you choose
              to connect. Your existing deployment remains the starting point.
            </p>
            <div className="event-tags">
              <span>Model name</span>
              <span>Input events</span>
              <span>Output events</span>
              <span>Feedback</span>
            </div>
          </Reveal>
          <Reveal className="gpt-prompt">
            <div>
              <span className="prompt-symbol">↳</span>
              <span>THEN TELL GPT</span>
            </div>
            <blockquote>
              “Integrate Accelerate Inference for our product-image workload in
              this deployment repo. Connect our model name and selected data
              events.”
            </blockquote>
            <span className="prompt-foot">
              Your instruction. Our plugin. Integration handled.
            </span>
          </Reveal>
        </div>
        <Reveal className="integration-wrap">
          <IntegrationDiagram />
        </Reveal>
      </section>
      <section className="observe-section wrap">
        <Reveal className="section-heading-row">
          <div>
            <span className="chapter-number">02 / OBSERVE</span>
            <h2>
              See the work.
              <br />
              <span>See what improves.</span>
            </h2>
          </div>
          <p>
            A simple dashboard shows your workload signals, optimisation
            progress, and model versions. One place to understand what is
            happening and what is ready.
          </p>
        </Reveal>
        <Reveal>
          <DashboardPreview />
        </Reveal>
      </section>
      <section className="versioning-section wrap">
        <Reveal className="versioning-copy">
          <span className="chapter-number">03 / ADAPT & VERSION</span>
          <h2>
            Usage becomes signal.
            <br />
            Signal becomes
            <br />
            <span>your next model.</span>
          </h2>
          <p>
            We distil your workload’s patterns into a more focused model, check
            it against your quality requirements, and keep a version history of
            the results.
          </p>
          <p>
            Each version makes the changes and comparisons visible. You decide
            which version belongs in production.
          </p>
        </Reveal>
        <Reveal className="versioning-flow">
          {[
            [
              "01",
              "Capture the signal",
              "Inputs, outputs, and the feedback that defines a useful result.",
            ],
            [
              "02",
              "Distil the workload",
              "Adapt the model’s general capability to the job it actually does.",
            ],
            [
              "03",
              "Validate the result",
              "Compare quality and efficiency on your workload before release.",
            ],
            [
              "04",
              "Keep the version",
              "A distinct model version, with its optimisation record and lineage.",
            ],
          ].map(([number, title, body]) => (
            <div key={number}>
              <span>{number}</span>
              <div>
                <h3>{title}</h3>
                <p>{body}</p>
              </div>
            </div>
          ))}
        </Reveal>
      </section>
      <section className="delivery-section wrap">
        <Reveal className="section-heading-row">
          <div>
            <span className="chapter-number">04 / OWN & DEPLOY</span>
            <h2>
              It’s your version.
              <br />
              <span>Choose where it runs.</span>
            </h2>
          </div>
          <p>
            The outcome is a model adapted to your company’s workload. Own that
            version, then choose the delivery that fits your team.
          </p>
        </Reveal>
        <div className="delivery-options">
          <Reveal className="delivery-option">
            <ModelDrawing />
            <div>
              <span className="micro-label">ON YOUR INFRASTRUCTURE</span>
              <h3>Download the model.</h3>
              <p>
                Take the adapted model version and run it in your own
                environment. Your workload’s intelligence stays in your hands.
              </p>
            </div>
            <span className="delivery-arrow">↙</span>
          </Reveal>
          <Reveal className="delivery-option">
            <ModelDrawing type="host" />
            <div>
              <span className="micro-label">HOSTED BY US</span>
              <h3>Let us host it.</h3>
              <p>
                Use the adapted version through our hosted offering. We run the
                model, while you keep control of the version your workload uses.
              </p>
            </div>
            <span className="delivery-arrow">↗</span>
          </Reveal>
        </div>
        <p className="delivery-note">
          Model rights and delivery options follow the underlying model licence
          and your agreement with us.
        </p>
      </section>
      <section className="product-questions wrap">
        <Reveal>
          <Eyebrow>A FEW THINGS, MADE CLEAR</Eyebrow>
          <h2>
            Simple to start.
            <br />
            <span>Clear on the details.</span>
          </h2>
        </Reveal>
        <div>
          {PRODUCT_FAQS.map(({ q, a }) => (
            <Reveal className="product-answer" key={q}>
              <h3>{q}</h3>
              <p>{a}</p>
            </Reveal>
          ))}
        </div>
      </section>
      <Closing product />
    </>
  );
}

function Vision() {
  const reduced = useContext(MotionContext);
  const articleRef = useRef<HTMLElement>(null);
  const { scrollYProgress } = useScroll({
    target: articleRef,
    offset: ["start start", "end end"],
  });
  return (
    <>
      <section className="vision-hero wrap">
        <Reveal>
          <Eyebrow>OUR VISION</Eyebrow>
          <h1>
            The future of AI
            <br />
            is more <span>specific.</span>
          </h1>
          <div className="vision-deck">
            <span>AN IDEA WE’RE BUILDING TOWARDS</span>
            <p>
              Intelligence that adapts to the work.
              <br />
              Value that stays with the people
              <br />
              whose experience created it.
            </p>
          </div>
        </Reveal>
        <div className="vision-hero-line" aria-hidden="true">
          <svg viewBox="0 0 1100 130" fill="none">
            {Array.from({ length: 11 }, (_, i) => (
              <path
                key={i}
                d={`M0 ${8 + i * 11}C350 ${8 + i * 11} 470 65 590 65S850 ${40 + i * 5} 1100 ${40 + i * 5}`}
                stroke={i === 5 ? "#ff643d" : "#333c3f"}
                strokeWidth={i === 5 ? 1.5 : 0.7}
              />
            ))}
            <circle cx="590" cy="65" r="7" stroke="#ff643d" />
            <circle cx="590" cy="65" r="2" fill="#ff643d" />
          </svg>
        </div>
      </section>
      <section className="vision-opening wrap">
        <Reveal>
          <span className="chapter-number">THE PREMISE</span>
          <h2>
            A model should become
            <br />
            more useful the longer
            <br />
            <span>it works for you.</span>
          </h2>
        </Reveal>
        <Reveal>
          <p>
            General models give us extraordinary capability. Production gives
            that capability a purpose: a particular company, a particular
            workflow, a particular definition of a good result.
          </p>
          <p>
            As businesses put AI to work, they need more certainty. Quality must
            hold. Costs must make sense. Company data needs a clear boundary.
            And the value created by that data should belong to the company.
          </p>
          <p className="vision-emphasis">
            We believe adaptation is how these needs come together.
          </p>
        </Reveal>
      </section>
      <section className="vision-body wrap" ref={articleRef}>
        <aside className="vision-index">
          <span className="micro-label">THE PRINCIPLES</span>
          <nav aria-label="Vision chapters">
            {VISION_CHAPTERS.map(({ id, short }, i) => (
              <a href={`#${id}`} key={id}>
                <span>0{i + 1}</span>
                {short}
              </a>
            ))}
          </nav>
          <div className="reading-track">
            <motion.span style={{ scaleY: reduced ? 1 : scrollYProgress }} />
          </div>
        </aside>
        <div className="vision-chapters">
          {VISION_CHAPTERS.map(({ id, title, paragraphs }, i) => (
            <article id={id} key={id}>
              <Reveal>
                <span className="chapter-number">0{i + 1}</span>
                <h2>{title}</h2>
                {paragraphs.map((text, j) => (
                  <p key={j}>{text}</p>
                ))}
              </Reveal>
            </article>
          ))}
        </div>
      </section>
      <section className="vision-end wrap">
        <Reveal>
          <span className="vision-asterisk" aria-hidden="true">
            ✳
          </span>
          <blockquote>
            Your company’s experience
            <br />
            should become
            <br />
            <span>your company’s intelligence.</span>
          </blockquote>
          <p>
            That is the future we are building.
            <br />
            One workload. One better model. One version you own.
          </p>
          <TextLink href="/product/">
            See the product behind the philosophy
          </TextLink>
        </Reveal>
      </section>
      <Closing />
    </>
  );
}

export default function App() {
  const systemReduced = Boolean(useReducedMotion());
  const [manualReduced, setManualReduced] = useState(false);
  const reduced = systemReduced || manualReduced;
  return (
    <MotionContext.Provider value={reduced}>
      <MotionConfig reducedMotion={reduced ? "always" : "never"}>
        <div className={`site page-${page}${reduced ? " reduced-motion" : ""}`}>
          <a href="#main" className="skip-link">
            Skip to content
          </a>
          <Navigation />
          <main id="main">
            {page === "profiling" ? <Profiler /> : page === "chat" ? <Chat /> : page === "product" ? (
              <Product />
            ) : page === "vision" ? (
              <Vision />
            ) : (
              <Landing />
            )}
          </main>
          <Footer
            reduced={reduced}
            systemReduced={systemReduced}
            onToggle={() => setManualReduced((v) => !v)}
          />
        </div>
      </MotionConfig>
    </MotionContext.Provider>
  );
}
