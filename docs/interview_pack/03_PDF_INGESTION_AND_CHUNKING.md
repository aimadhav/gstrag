# PDF ingestion and chunking

Think of parsing as reconstructing the document and chunking as choosing the units a search engine returns. A text extractor can recover words while losing which heading or table row gives those words meaning. Docling creates structured elements and source anchors. The project preserves the raw parse, derives a cleaned representation, and applies all three chunkers to that common input.

| Option | Mechanism | Failure mode |
|---|---|---|
| Fixed windows | Up to 512 tokens with 64 tokens of overlap in the experiment | Crosses boundaries, duplicates evidence, can fragment an exception |
| Hierarchical | Groups around detected document elements and headings | Tiny elements lose neighbouring details and oversized elements remain possible |
| Docling HybridChunker | Token-aware splitting and peer merging on document structure | Depends on correct structure and may still split related facts |
| Parent context | Retrieve a smaller child and optionally expand to its section | A large parent consumes the budget before another required passage fits |

A short child about an exception may rank well, but the rule that defines it can live elsewhere. In the tested parent policy, use the full parent when it fits and preserve the child otherwise. Live book context uses complete chunks. Cases remain in source order. A rigid facts/issue/ruling extraction pass could misattribute a quoted authority or invent a missing field, and current benchmarking gives no reason to add it.

**Walkthrough.** Show the original page, Docling item and page anchor, cleaned heading, chunk text, and final citation. Point out that split items can inherit a wider PDF-page span. For an image-only diagram explain how reviewed transcription restored searchability while preserving the picture reference. For scans, OCR needs its own audit of numbers, headings and table structure.

See [the first chunking experiment](90_project_notes/EXPERIMENT_01.md), [firm-book repairs](90_project_notes/EXPERIMENT_02_REPAIRS.md) and [ICAI structure repair](90_project_notes/EXPERIMENT_04_STRUCTURE_REPAIR.md).

## Practice questions

### Q009 Why Docling over pdfplumber or a plain extractor?

**Answer.** I needed element structure, heading context, tables and source/page provenance, not only a text string. Docling supplied a useful representation for those needs. Plain extraction is simpler for clean linear documents and can be a diagnostic baseline, but it was not the agreed main pipeline. Docling still made errors: repeated headers became headings and an image-only diagram needed a source-bound reviewed transcription. Tool capability is not proof of correct extraction on every page. [R1]

**If pressed.** How would you choose between OCR, text extraction and visual retrieval for a new PDF?

### Q010 What actual parsing failures did you repair?

**Answer.** The audits found ambiguous numbering, running headers, a reading-order problem, footnote ownership issues and a missing diagram. Repairs used conservative furniture detection and a reviewed outline/transcription bound to source and parse checksums. I checked ownership of actual source references rather than trusting a cleaner-looking Markdown export. The ICAI audit checked 98 canonical references. These are reviewed repairs for known layouts, not a universal automatic hierarchy detector.

**If pressed.** How do you prevent a repair for one edition from silently modifying another edition?

### Q011 How do you handle tables and multi-page elements?

**Answer.** Preserve a coherent source element and its page/item anchors, then inspect whether serialization retains conditions and qualifiers. A notification insertion may continue over a page boundary; splitting only by page can separate the rule from its conditions. Conversely, a split chunk can inherit a broad page span from one multi-page element. I expose that provenance honestly and do not claim word-level page localization that the implementation has not established.

**If pressed.** Why can joining two table cells change the meaning of a purported quotation?

### Q012 Why not extract case title, facts, issue, ruling and firm opinion into a schema?

**Answer.** The accepted scope preserves case discussions in source order without forcing that schema. Legal discussions can mix facts, commentary and quoted rulings, and a field extractor could omit qualifications while appearing more structured. Headings and source provenance are sufficient for this version. A case schema would be a separate extraction task with labels, completeness checks and review, not something to add because those labels look useful in an architecture diagram.

**If pressed.** When would explicit case structuring provide enough retrieval or UX benefit to justify it?

### Q013 Which chunking methods did you compare?

**Answer.** Fixed-size windows were the baseline. Hierarchical chunks followed document structure. Docling hybrid chunks combined structure with token-aware splitting and compatible merging. The comparison held source content, tokenizer, heading prefixes, embedding model and retrieval settings consistent. It measured labelled evidence in both top-K results and the final context budget. Hybrid chunking here is not embedding-distance semantic splitting, and it is not hybrid keyword/vector search. [R1]

**If pressed.** What would an embedding-similarity splitter add, and what might it accidentally separate?

### Q014 Why use roughly 512-token chunks and a 2,048-token context budget?

**Answer.** They are controlled engineering settings for a small experiment and manageable evidence payloads, not proven optimal constants. Smaller passages can improve specificity but separate conditions; larger ones can dilute matches and crowd out other evidence. The live app packs complete book chunks under its retrieved-context budget and may skip a chunk that will not fit. Total model input also includes instructions, the question and history, so 2,048 is not the model's full context window.

**If pressed.** How would you compare 256, 512 and 1,024 tokens without giving one method more total evidence?

### Q015 Did hybrid chunking win?

**Answer.** It was the provisional candidate based on development coverage, not a universal winner. On 18 answerable development questions it achieved full evidence recall at five, versus 97.22 percent for fixed windows and 87.50 for hierarchical chunks. On the frozen nine answerable held-out questions, all methods had complete context evidence. Hierarchical had the highest recorded MRR@10. I would report that tie and ranking difference instead of saying hybrid achieved perfect chatbot accuracy.

**If pressed.** Why was the unsupported held-out question excluded from retrieval recall?

### Q016 When would you prefer a different chunker?

**Answer.** Use fixed windows as a cheap baseline or when source structure is unreliable. Prefer hierarchical units when small precise elements and their provenance are already coherent. Consider semantic boundaries when topic shifts are poorly expressed by headings, but validate that exceptions stay attached. I would choose using evidence completeness, ranking, context consumption and latency on a new labelled set. The right answer depends on document layout and query distribution, not the chunker's name.

**If pressed.** Why should chunk count alone never decide the winner?

### Q017 What is parent-child retrieval and do you use it?

**Answer.** The idea is to retrieve a specific child and optionally attach its broader section context. I evaluated child-only, neighbouring and parent expansion separately from chunking. The initial hybrid child-only context already covered the labelled evidence; parent expansion did not demonstrate a coverage improvement. The live chat uses complete hybrid chunks, not a general dynamic parent-expansion policy. Parent structures remain useful source metadata and an experiment, rather than an inflated production claim.

**If pressed.** Show a question for which the parent contains a condition missing from the child.

### Q018 What happens when a parent is too big?

**Answer.** The experimental expansion policy includes the full parent only if it fits; otherwise it keeps the matching child. Taking only the beginning of a parent could remove the very passage that caused the retrieval hit. A selective window around the child would be a reasonable future experiment, but it needs boundary tests for definitions and exceptions. The current application instead prefers complete candidate book chunks within the fixed context budget.

**If pressed.** How would you avoid showing the same parent several times for multiple child hits?

### Q019 Why can neighbouring-context expansion hurt?

**Answer.** Every neighbouring element consumes budget, whether or not it supports the question. It may displace a second required passage from another section. Some development results showed this loss, so I did not assume that more surrounding text is always better. Deduplication and section boundaries help, but the meaningful measure is whether all required evidence survives packing. A token-efficient collection of children can outperform a larger but less complete context.

**If pressed.** What would you measure besides recall@10 to expose this problem?

### Q020 Why did token counting need a regression test?

**Answer.** One diagnostic exceeded the context cap by one token after a prefix was cut using offsets from the full passage. The prefix tokenized differently when encoded alone. The repair counted the actual emitted prefix and moved the cut back until it fit. Later application packing also avoided cutting book chunks mid-definition. The lesson is to validate the representation actually sent to the generator, not only an intermediate token count.

**If pressed.** Why can chunk-prefix metadata consume a material part of a small context budget?
