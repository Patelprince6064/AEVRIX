export const NAV_LINKS = [
  { label: "Capabilities", href: "#capabilities" },
  { label: "How It Works", href: "#how-it-works" },
  { label: "Use Cases", href: "#use-cases" },
  { label: "Security", href: "#security" },
  { label: "Architecture", href: "#architecture" },
  { label: "Roadmap", href: "#roadmap" },
  { label: "FAQ", href: "#faq" }
];

export const CAPABILITIES = [
  {
    icon: "🧠",
    title: "Intelligent Planning",
    description: "Break complex objectives into structured, executable steps."
  },
  {
    icon: "🔧",
    title: "Tool Calling",
    description: "Select and use appropriate tools during task execution."
  },
  {
    icon: "🌐",
    title: "Web Intelligence",
    description: "Search and analyze information when external knowledge is required."
  },
  {
    icon: "💻",
    title: "Code Execution",
    description: "Generate, execute, debug, and verify code in real time."
  },
  {
    icon: "💾",
    title: "Memory",
    description: "Retain useful context and personalize future interactions."
  },
  {
    icon: "📚",
    title: "Knowledge Retrieval",
    description: "Use project and document knowledge through retrieval systems."
  },
  {
    icon: "✅",
    title: "Verification",
    description: "Evaluate outputs and detect errors before final delivery."
  },
  {
    icon: "🤖",
    title: "Agent Orchestration",
    description: "Coordinate specialized agents for complex tasks."
  },
  {
    icon: "⚡",
    title: "Workflow Automation",
    description: "Turn repeated multi-step operations into reusable workflows."
  }
];

export const CAPABILITY_STATUS = {
  available: [
    "Chat",
    "Context",
    "Memory",
    "Planning",
    "Tool Calling",
    "Web Search",
    "Python",
    "Code Execution",
    "Code Debugging",
    "Verification",
    "Authentication",
    "Authorization"
  ],
  building: [
    "RAG",
    "File Processing",
    "Multi-Agent",
    "Workflows",
    "Scheduler",
    "Browser",
    "Computer Use",
    "Advanced User Isolation"
  ]
};

export const HOW_IT_WORKS_STEPS = [
  {
    number: "01",
    title: "Understand",
    description: "Understand the user's objective."
  },
  {
    number: "02",
    title: "Plan",
    description: "Break the objective into steps."
  },
  {
    number: "03",
    title: "Decide",
    description: "Select agents and tools."
  },
  {
    number: "04",
    title: "Act",
    description: "Execute the required operations."
  },
  {
    number: "05",
    title: "Observe",
    description: "Analyze tool outputs."
  },
  {
    number: "06",
    title: "Verify",
    description: "Check the result."
  },
  {
    number: "07",
    title: "Adapt",
    description: "Retry or replan when necessary."
  },
  {
    number: "08",
    title: "Complete",
    description: "Deliver the final result."
  }
];

export const USE_CASES = [
  {
    title: "Developer",
    prompt: "Analyze my project and identify performance issues.",
    flow: ["Inspect", "Analyze", "Research", "Recommend", "Verify"]
  },
  {
    title: "Researcher",
    prompt: "Research AI agent architectures and create a report.",
    flow: ["Search", "Collect", "Compare", "Verify", "Write"]
  },
  {
    title: "Data Analyst",
    prompt: "Analyze this dataset and identify important patterns.",
    flow: ["Load", "Clean", "Analyze", "Verify", "Explain"]
  },
  {
    title: "Student",
    prompt: "Analyze these notes and create a study plan.",
    flow: ["Read", "Understand", "Organize", "Plan", "Deliver"]
  },
  {
    title: "Business",
    prompt: "Create a weekly market research report.",
    flow: ["Research", "Analyze", "Generate", "Verify", "Deliver"]
  }
];

export const SECURITY_FEATURES = [
  {
    icon: "🔐",
    title: "Authentication",
    description: "Secure user identity verification for all agent interactions."
  },
  {
    icon: "🛡️",
    title: "Authorization",
    description: "Role-based access control ensuring users can only access permitted resources."
  },
  {
    icon: "🔑",
    title: "Tool Permissions",
    description: "Granular control over which tools agents can use and when."
  },
  {
    icon: "✅",
    title: "Verification",
    description: "Output validation to ensure accuracy and prevent harmful actions."
  },
  {
    icon: "👤",
    title: "User Isolation",
    description: "Strict separation between different users' data and agent sessions."
  },
  {
    icon: "📦",
    title: "Sandboxed Execution",
    description: "Code and tool execution in isolated, controlled environments."
  },
  {
    icon: "🛡️",
    title: "Prompt Injection Defense",
    description: "Protection against adversarial attacks targeting agent behavior."
  },
  {
    icon: "📊",
    title: "Activity Monitoring",
    description: "Complete audit trail of all agent actions and decisions."
  }
];

export const ROADMAP = {
  now: [
    "AI Chat",
    "Planning",
    "Memory",
    "Tool Calling",
    "Web Search",
    "Python",
    "Code Execution",
    "Verification",
    "Authentication",
    "Authorization"
  ],
  next: [
    "RAG",
    "File Processing",
    "Multi-Agent Orchestration",
    "Workflow Engine",
    "Scheduler"
  ],
  future: [
    "Advanced Browser Automation",
    "Computer Use",
    "Long-Running Agents",
    "Advanced Recovery",
    "Adaptive Agent Intelligence",
    "Large-Scale Agent Orchestration"
  ]
};

export const TECHNOLOGY_STACK = {
  ai: {
    label: "AI",
    items: ["LLMs", "Tool Calling", "Agent Architecture"]
  },
  backend: {
    label: "Backend",
    items: ["Python", "FastAPI", "APIs", "Workers"]
  },
  intelligence: {
    label: "Intelligence",
    items: ["Memory", "RAG", "Planning", "Verification"]
  },
  infrastructure: {
    label: "Infrastructure",
    items: ["Database", "Redis", "Docker", "Cloud"]
  },
  frontend: {
    label: "Frontend",
    items: ["React", "TypeScript", "Tailwind CSS"]
  }
};

export const FAQ_ITEMS = [
  {
    question: "What is AEVRIX?",
    answer: "AEVRIX is an autonomous AI agent platform designed to transform natural-language goals into controlled multi-step task execution."
  },
  {
    question: "Is AEVRIX just another chatbot?",
    answer: "No. AEVRIX is designed around planning, tool use, execution, verification, and automation."
  },
  {
    question: "Can AEVRIX use tools?",
    answer: "Yes, where supported and authorized."
  },
  {
    question: "Can AEVRIX remember information?",
    answer: "AEVRIX includes memory capabilities for relevant context."
  },
  {
    question: "Can AEVRIX work with private documents?",
    answer: "This is part of the RAG/file-processing roadmap."
  },
  {
    question: "Is AEVRIX fully autonomous?",
    answer: "AEVRIX is designed for controlled autonomy. Sensitive operations require appropriate permissions or approval."
  },
  {
    question: "Is AEVRIX production-ready?",
    answer: "AEVRIX is currently in active development with core capabilities available."
  }
];

export const ARCHITECTURE_NODES = [
  { id: "user", label: "User Interface", x: 50, y: 50 },
  { id: "gateway", label: "API Gateway", x: 50, y: 150 },
  { id: "auth", label: "Authentication", x: 150, y: 150 },
  { id: "orchestrator", label: "Agent Orchestrator", x: 50, y: 250 },
  { id: "planner", label: "Planning Engine", x: 150, y: 250 },
  { id: "memory", label: "Memory Store", x: 250, y: 250 },
  { id: "tools", label: "Tool Registry", x: 50, y: 350 },
  { id: "execution", label: "Execution Engine", x: 150, y: 350 },
  { id: "verification", label: "Verification", x: 250, y: 350 },
  { id: "output", label: "Result Output", x: 150, y: 450 }
];

export const ARCHITECTURE_EDGES = [
  { from: "user", to: "gateway" },
  { from: "gateway", to: "auth" },
  { from: "gateway", to: "orchestrator" },
  { from: "orchestrator", to: "planner" },
  { from: "orchestrator", to: "memory" },
  { from: "orchestrator", to: "tools" },
  { from: "tools", to: "execution" },
  { from: "execution", to: "verification" },
  { from: "verification", to: "output" }
];