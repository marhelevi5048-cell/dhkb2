# ACM DocEng Short Paper Writing Plan

## Paper Positioning

This project should be presented as an AI-powered document engineering system, not simply as a digital humanities website or a generic chatbot. The core research claim is:

> DH-TechNavigator transforms vague digital humanities project requirements into structured, traceable, and reusable technology route recommendation documents.

The system is most aligned with the DocEng theme of AI-powered document solutions and LLM integration. It also connects naturally to sustainability, trust, and educational applications.

## Proposed Title

DH-TechNavigator: An AI-Powered Document Engineering System for Traceable Technology Route Recommendation in Digital Humanities Education

## Core Problem

In digital humanities courses, students often have a project idea but do not know how to turn it into an executable technical route. A student may know that they want to study local gazetteers, historical maps, museum collections, intangible cultural heritage, or bibliographic data, but they may not know which data model, method, toolchain, workflow, and evidence structure to use.

Direct LLM prompting can generate fluent answers, but it often has four problems:

1. The recommendation source is unclear.
2. Tool choices are unstable or too generic.
3. The answer lacks traceable evidence from literature and cases.
4. The output is not organized as a reusable project document.

## System Idea

DH-TechNavigator uses a document-centered workflow:

1. Parse the student requirement.
2. Match the requirement to a digital humanities ontology and knowledge graph.
3. Retrieve relevant local literature fragments and online cases.
4. Compress long evidence fragments into short evidence cards.
5. Use an external LLM or local template to generate a technology route document.
6. Display graph reasoning, evidence cards, quality checks, and full provenance for later verification.

The LLM is not treated as the only intelligence source. It is used as a final document synthesis component after graph reasoning and RAG evidence preparation.

## Contributions

Contribution 1: A structured document model for digital humanities technology route recommendation.

The system models project requirements, data materials, DH tasks, methods, tools, toolchains, workflow steps, expected outputs, risks, and evidence links as reusable document components.

Contribution 2: A hybrid AI document generation workflow.

The workflow combines knowledge graph reasoning, local RAG retrieval, evidence compression, external LLM integration, and template fallback. This makes the generated document more stable and traceable than direct LLM prompting.

Contribution 3: A preliminary educational application and evaluation plan.

The system can be evaluated with digital humanities course project topics by comparing it with direct LLM prompting in terms of completeness, relevance, traceability, readability, revision effort, and generation cost.

## Suggested Paper Structure

### 1. Introduction

Explain why technology route planning is difficult in digital humanities education. Emphasize that students need more than a list of tools: they need a structured document that connects materials, tasks, methods, tools, workflows, and evidence.

Then introduce the limitation of direct LLM answers: fluent but weakly grounded, hard to verify, and hard to reuse as a course project document.

End the section with the three contributions above.

### 2. Related Work

Keep this section short. It can cover three groups of work:

1. AI-powered document systems and document engineering workflows.
2. Retrieval-augmented generation and grounded document generation.
3. Digital humanities education, tools, and project-based learning.

The goal is not to write a full survey. The goal is to show that this project belongs to document engineering because it focuses on the generation, structure, provenance, and reuse of a recommendation document.

### 3. System Design

Describe the system pipeline:

```text
Project requirement
-> requirement parser
-> ontology and knowledge graph matching
-> RAG literature and case retrieval
-> evidence card compression
-> LLM or template-based document synthesis
-> traceable recommendation document
```

This section should include a system architecture figure and explain the backend and frontend modules.

Backend modules include document upload, metadata extraction, parsing, knowledge extraction, ontology construction, graph recommendation, vector/RAG retrieval, LLM configuration, and solution generation.

Frontend modules include dashboard, document library, parsing tasks, knowledge graph, recommendation page, evidence cards, graph reasoning panel, model integration, and system status.

### 4. Document Model

This is the most DocEng-specific part. Describe the generated route document as a structured object:

```text
RouteDocument = {
  project_goal,
  data_materials,
  core_tasks,
  methods,
  tools,
  toolchains,
  workflow_steps,
  expected_outputs,
  risks,
  evidence_cards,
  provenance_links
}
```

Explain that the system does not output a loose answer. It assembles a document from typed components so that the result can be inspected, revised, exported, and reused.

### 5. Knowledge Graph and RAG Workflow

Explain the roles of graph reasoning and RAG separately.

The knowledge graph answers:

> Given this requirement, which methods, technologies, tools, data objects, and outcomes are connected?

The RAG module answers:

> Which parsed literature fragments and digital humanities cases support this recommendation?

The evidence card layer reduces answer length and improves readability. Instead of showing long raw fragments first, the system shows compact cards such as method evidence, tool evidence, data evidence, risk reminder, and case reference.

### 6. Trust and Sustainability Design

Trust mechanisms:

1. Source attribution for literature and cases.
2. Evidence cards for readable provenance.
3. Graph reasoning to show how the requirement connects to methods and tools.
4. Quality checks for evidence sufficiency, toolchain completeness, and generation mode.
5. Human review for extracted entities and relations.

Sustainability mechanisms:

1. Retrieval-first generation to reduce unnecessary LLM calls.
2. Evidence compression to reduce prompt length.
3. Template fallback when no model is configured.
4. Local vector cache and reusable knowledge graph.
5. No large model training, only lightweight integration.

### 7. Preliminary Evaluation

Use 8 to 12 digital humanities project prompts, for example:

1. Local gazetteer-based historical person relation network.
2. Ancient text OCR and text analysis.
3. Historical map GIS visualization.
4. Museum collection metadata organization.
5. Intangible cultural heritage image/video resource management.
6. Literary character relation analysis.
7. Red culture resource visualization.
8. Keyword co-occurrence and research trend analysis.

Compare:

1. Direct LLM prompting.
2. DH-TechNavigator.

Suggested metrics:

1. Route completeness.
2. Tool relevance.
3. Evidence traceability.
4. Explanation clarity.
5. Document readability.
6. Revision effort.
7. LLM calls or token usage.

### 8. Discussion and Limitations

Be honest about limitations:

1. The current knowledge base is still limited by uploaded literature.
2. The ontology needs continuous refinement for different DH scenarios.
3. Extraction quality depends on PDF parsing and metadata quality.
4. The evaluation is preliminary and should be expanded in real classroom settings.

### 9. Conclusion

Conclude that DH-TechNavigator demonstrates how LLMs can be integrated into a traceable, document-centered workflow for digital humanities education. The contribution is not a stronger foundation model, but a more controllable document engineering process around requirement parsing, evidence retrieval, graph reasoning, and document synthesis.

## One-Sentence Pitch

DH-TechNavigator is an AI-powered document engineering system that turns vague digital humanities project ideas into structured, evidence-grounded, and reusable technology route recommendation documents.

