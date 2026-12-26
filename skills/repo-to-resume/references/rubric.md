# Resume Bullet Rubric

## Contents

1. [Formula](#formula)
2. [Action verbs](#action-verbs)
3. [Banned words and phrases](#banned-words-and-phrases)
4. [Role keywords](#role-keywords)
5. [Numbers that hold up](#numbers-that-hold-up)
6. [Before and after](#before-and-after)
7. [Final checklist](#final-checklist)
8. [Sources](#sources)

## Formula

**Action + Mechanism + Impact**, also known as XYZ: accomplished **X**, measured by **Y**, by doing **Z**.

| Part | Question it answers | Weak | Strong |
|---|---|---|---|
| Action | What did you do? | Worked on an API | Architected a rate-limited API |
| Mechanism | How, technically? | using Redis | with a Redis sliding-window counter |
| Impact | What changed? | for better performance | cutting p95 latency from [X ms] to [Y ms] |

With no number available, end on a verifiable result: what is now prevented, automated, supported, or enforced.

Style:

- One accomplishment and two or three technologies per bullet, at most 220 characters.
- Strongest and most role-relevant bullet first. A skimming reader may stop there.
- Put the result or its number early when it is the best part: "Cut p99 latency from [X ms] to [Y ms] by ...".
- Past tense, no "I", digits for numbers, no closing period.
- Name the thing built and who or what it serves. "Built an app" says neither.
- If a bullet wraps, avoid leaving only 1-4 words on the last line.

## Action verbs

Pick the verb that matches what was actually done, and do not repeat one within a project. "Led" and "Directed" need evidence of leading people. Avoid inflated verbs such as "Spearheaded" and "Orchestrated"; a plain "Built" with a strong mechanism reads better.

- **Architecture/Systems:** Architected, Built, Designed, Decoupled, Engineered, Implemented, Integrated, Migrated, Modularized, Partitioned, Refactored
- **Performance/Optimization:** Accelerated, Batched, Cached, Compressed, Cut, Eliminated, Optimized, Parallelized, Profiled, Reduced, Streamlined, Tuned
- **AI/Data Pipelines:** Benchmarked, Curated, Deployed, Distilled, Evaluated, Fine-tuned, Indexed, Ingested, Quantized, Served, Trained, Vectorized
- **Reliability/Testing:** Automated, Containerized, Debugged, Enforced, Hardened, Instrumented, Isolated, Monitored, Secured, Stabilized, Tested, Validated

## Banned words and phrases

| Avoid | Why | Do this instead |
|---|---|---|
| worked on | Hides what you did | Name the action: Built, Designed, Migrated |
| helped with, assisted | Hides your share | Name the part you owned |
| responsible for | Describes a duty, not a result | Say what you delivered |
| utilized, leveraged, enhanced | Filler for "used" | Name the mechanism: "with Redis" |
| cutting-edge, state-of-the-art | Unprovable | Name the technology or benchmark |
| robust, scalable, seamless | Claims without evidence | State the failure handled or the load tested |
| various, several, multiple | Vague | Give the count or the names |
| passionate, innovative, synergy | Says nothing technical | Delete |

**Weak opening verbs to flag:** Made, Did, Used, Handled, Participated, Contributed, Involved, Tried, Learned.

## Role keywords

Use a term only where the repo or the user supports it. Report the others as gaps.

- **Backend/Systems SWE:** REST, gRPC, distributed systems, concurrency, caching, message queues, SQL, schema design, indexing, transactions, Docker, Kubernetes, CI/CD, observability, p95/p99 latency, throughput
- **AI/ML Infrastructure:** PyTorch, model serving, inference, batching, quantization, GPU, CUDA, distributed training, vector search, RAG, embeddings, evaluation, data pipelines, ONNX, vLLM, tokens/sec
- **Full-Stack:** React, TypeScript, Next.js, Node.js, REST, GraphQL, authentication, SQL, state management, responsive UI, accessibility, end-to-end testing, CI/CD, cloud deployment, Core Web Vitals
- **Quant Dev/Trading Systems:** C++, Python, low latency, p50/p99 latency, throughput, lock-free, memory layout, cache locality, multithreading, networking, market data, order book, backtesting, out-of-sample validation, transaction costs, numerical methods, Linux, profiling
- **New Grad SWE:** data structures, algorithms, object-oriented design, REST, SQL, Git, unit testing, code review, debugging, Linux, Docker, CI/CD, plus the project's main languages

What each track rewards:

- **Backend/Systems SWE:** correctness under failure and load
- **AI/ML Infrastructure:** cost, speed, and quality of serving or training
- **Full-Stack:** a feature carried from UI to database to deployment
- **Quant Dev/Trading Systems:** correctness first, then measured speed, with honest test conditions and stated limits
- **New Grad SWE:** fundamentals, ownership, and a finished, tested project

## Numbers that hold up

Not every bullet needs a number. On resumes people shared as having passed a quant-firm screen, about 44% of bullets carry one. Two strong numbers beat four weak ones.

A performance number needs enough context to survive "how did you measure that?": the workload, the baseline, and the conditions (hardware, sample size, or number of runs). Put the essential part in the bullet and the rest in the user's notes.

- **Prefer before and after** to a bare percentage: "from [X ms] to [Y ms]", not "by [Z%]".
- **Keep runtime and throughput apart.** Cutting runtime by 25% raises throughput by about 33%, not 25%.
- **Label simulated work.** Say "synthetic", "simulated", or "backtested" when it was.
- **Scale counts too.** Services, integrations, or test cases can be counted from the repo when no performance data exists. Skip lines of code and commit counts.
- **Trading and ML results need their conditions:** held-out or out-of-sample data, the baseline beaten, and costs included. Never write "profitable" or a bare accuracy figure without them.
- **A stated limit adds credibility:** "trading a small accuracy loss for ..." sounds more real than a flawless result.

Ask for a missing condition through a placeholder, such as `[N] messages` or `[CPU model]`.

## Before and after

These projects are illustrative. Copy the structure, never the facts.

### Backend Systems

**Before:** Worked on a job queue using Redis and helped with making it more reliable.

**Safe/Verified:** Engineered a Go job queue on Redis Streams with idempotency keys and exponential-backoff retries, preventing duplicate execution when workers crash mid-job

**Impact-Optimized:** Engineered a Go job queue on Redis Streams with idempotency keys and backoff retries, sustaining [X jobs/sec] at [Y ms] p99 with [D] duplicate runs across [N] injected worker crashes

**Why it works:** "More reliable" becomes a named failure and the mechanism that handles it. The placeholders come from a load test and a crash test.

### AI/Inference Infra

**Before:** Responsible for a cutting-edge LLM server that utilized batching to be faster.

**Safe/Verified:** Built a PyTorch inference server with continuous batching and INT8 quantization, trading a small accuracy loss for serving a 7B model on a single 16 GB GPU

**Impact-Optimized:** Built a PyTorch inference server with continuous batching and INT8 quantization, raising throughput from [X] to [Y] tokens/sec on one 16 GB GPU with under [Z%] accuracy loss

**Why it works:** The trade-off is stated outright, which shows judgment. Hardware and model size give the numbers context.

### Full-Stack

**Before:** Made a website with React and Node where users can edit documents together.

**Safe/Verified:** Developed a collaborative editor in React and TypeScript with CRDT sync over WebSockets and PostgreSQL persistence, letting users edit offline and merge without conflicts

**Impact-Optimized:** Developed a collaborative React and TypeScript editor with CRDT sync over WebSockets, propagating edits in [X ms] p95 across [N] concurrent users and merging offline changes without conflicts

**Why it works:** The bullet follows the feature through every layer and ends on what users can do.

### Quant Dev/Trading Systems

**Before:** Built an ultra-low-latency HFT platform in C++ that improved performance by 25%.

**Safe/Verified:** Built a C++20 limit order book with a preallocated order pool and intrusive price-level queues, avoiding heap allocation on the hot path and checked against a reference matcher

**Impact-Optimized:** Cut p99 order-insert latency from [X ns] to [Y ns] over [N] synthetic messages by replacing heap allocation with a preallocated pool in a C++20 limit order book

**Why it works:** "HFT platform" claimed production use the project never had. The new version names the component, how correctness was checked, and the test workload.

## Final checklist

- Could the user explain this bullet for two minutes in an interview?
- Does every claim trace to a file, a scan fact, or the user's answer?
- Is every unmeasured number in brackets?
- Does the bullet open with a strong verb that no other bullet uses?
- Is it 220 characters or fewer?
- Could the user say how each number was measured, against what baseline?
- Is the strongest bullet first?

## Sources

The advice above draws on these. The resume statistics are self-reported by people who uploaded resumes, and only some are marked verified, so treat them as patterns and not proof of what gets someone hired.

- [Quant resumes that passed a screen](https://resumes.fyi/resume-examples/quant), 206 uploaded resumes: share of bullets with numbers
- [Quant Resume Examples](https://www.quantblueprint.com/blog/quant-resume-examples), Quant Blueprint: benchmark context, simulated work, runtime vs. throughput
- [The Quant Resume That Actually Gets Read](https://youngandcalculated.substack.com/p/the-quant-resume-that-actually-gets): measured numbers with stated limits
- [Google recruiters on the X-Y-Z formula](https://www.inc.com/bill-murphy-jr/google-recruiters-say-these-5-resume-tips-including-x-y-z-formula-will-improve-your-odds-of-getting-hired-at-google.html), Inc.
- [Strong bullets for technical resumes](https://careerservices.cns.utexas.edu/resources/resumes/strong-bullets-technical-resumes), UT Austin: what, why, and how
- r/EngineeringResumes wiki: style, verbs, and line wrapping
