export const CONTACT_HREF =
  "mailto:paras@xgaming.club?subject=Bring%20a%20workload%20to%20Accelerate%20Inference";

export const PRODUCT_FAQS = [
  {
    q: "What do I need to connect?",
    a: "A workload, the model name, and access to the relevant data events. Our GPT plugin handles the integration in your deployment repository. You choose the events that are shared.",
  },
  {
    q: "Does the model change after every request?",
    a: "Usage adds signal over time. We use that signal to create, evaluate, and version adapted models. A new version is visible in your workload history; your production model does not silently change with every request.",
  },
  {
    q: "How is quality maintained?",
    a: "We establish the quality requirements for your workload and compare candidates against them. Efficiency gains are evaluated alongside quality. Adaptation aims to preserve the quality you need, rather than produce identical outputs.",
  },
  {
    q: "What about privacy and ownership?",
    a: "The integration is scoped to the workload and events you choose. The adapted model version belongs to your company, subject to the base model licence and our agreement. You can download the model or choose our hosting.",
  },
  {
    q: "Will my model and workload fit?",
    a: "Bring us the model name and a description of the work it does. We will confirm compatibility, the signals needed, and the optimisation and delivery options for your workload.",
  },
];

export const VISION_CHAPTERS = [
  {
    id: "context",
    short: "Context gives capability a purpose",
    title: "General capability is the beginning.",
    paragraphs: [
      "A general model is built to serve many possible uses. A business asks it to do a particular job, repeatedly, under real constraints. The distance between those two things is where adaptation matters.",
      "Your workload has a shape: the inputs that arrive, the outputs people accept, the settings that work, and the failures that matter. A model built around that context can focus its capacity on what your business actually needs.",
      "Production AI should become more specific as our understanding of the work grows. Broad capability gives us the foundation. Experience gives it direction.",
    ],
  },
  {
    id: "signal",
    short: "Usage creates a signal",
    title: "The work itself is a source of learning.",
    paragraphs: [
      "Every inference event can tell us something about the task. Inputs describe demand. Outputs reveal behaviour. Feedback tells us whether the result was useful. Together, those signals create a picture of the workload that a benchmark alone cannot provide.",
      "We believe this experience should feed a deliberate cycle: capture the relevant signal, distil the useful capability, evaluate the result, and create a model version. The cycle repeats as the workload evolves.",
      "Adaptation does not mean uncontrolled change on every request. It means using accumulated experience to make the next version a better fit, with a clear record of how it was produced and what changed.",
    ],
  },
  {
    id: "quality",
    short: "Quality is the constant",
    title: "Improvement has to earn your trust.",
    paragraphs: [
      "Lower cost is useful when the result still meets the needs of the business. A faster model that misses the point is a different trade-off, and it should be recognised as one.",
      "The quality bar belongs to the workload. Candidates should be tested against it, using examples that were not used to train them. Their quality and efficiency should be compared under clear conditions, so teams can see what they are choosing.",
      "Certainty comes from this discipline: explicit expectations, visible evidence, and control over deployment. Model versioning makes adaptation something a team can review and adopt with intent.",
    ],
  },
  {
    id: "economics",
    short: "Efficiency follows relevance",
    title: "Specific work deserves better economics.",
    paragraphs: [
      "General capability carries a cost. For a recurring task, some of that capability may be unnecessary. Distillation gives us a way to retain what matters to the workload while reducing the compute required to serve it.",
      "We want the economics of AI to improve as teams understand and use it. More experience should create an opportunity for a more efficient model, rather than simply a larger bill.",
      "The gains will depend on the model, the workload, and its quality requirements. Our responsibility is to make those gains measurable and connect them to versions a business can actually use.",
    ],
  },
  {
    id: "privacy",
    short: "Privacy sets the boundary",
    title: "Company data deserves a deliberate scope.",
    paragraphs: [
      "The data that makes a workload distinctive is often the data a company most needs to protect. Privacy has to be part of the adaptation process from the beginning.",
      "That starts with control over what is connected: the workload, the model, and the data events needed to understand it. Teams should be able to define that scope and know what their integration is providing.",
      "Quality, efficiency, and privacy are requirements to design together. Adaptation should create useful intelligence within the boundaries a business sets around its data.",
    ],
  },
  {
    id: "ownership",
    short: "The value belongs to you",
    title: "Your experience should become an asset you own.",
    paragraphs: [
      "When a model improves because of your company’s work, that improvement carries value from your experience. We believe the resulting model version should belong to you.",
      "Ownership should be practical. Keep the versions associated with your workloads. Understand their lineage. Choose the version you deploy. Download the model to run in your environment, or have us host it for you.",
      "This is the direction of adaptable artificial intelligence: general models becoming specific, useful assets for the people who put them to work. Quality maintained. Costs made sustainable. Privacy respected. Value retained.",
    ],
  },
];
