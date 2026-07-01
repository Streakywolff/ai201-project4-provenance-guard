# ai201-project4-provenance-guard

## Overview
Provenance Guard is a backend system that analyzes submitted writing and estimates whether it is likely AI generated, likely human written or uncertain. instead of relying on single detectors, the sytem combines multiple signals to produce a confidence score, displays a transparency label for readers, stores every decision in an audit log, and allows creators to appeal classifications they believe are wrong.

# Architecture Overview
A piece of writing follows this path through the system:

```
User
   |
POST /submit
   |
   |
Groq AI Detection
   |
Stylometric Analysis
   |
Confidence Scoring
   |
Transparency Label
   |
Audit Log
   |
JSON Response
```

If the creator disagrees with the result:

```
POST /appeal
      |
Update Status
      |
Audit Log
      |
Confirmation Response
```

---

# Dectection Signal

## Signal 1 - Groq LLM

The first detection signal uses Groq
The model evaluates the submitted writing and returns:
-attribute
-confidence score
-reasoning

The LLM analyzes semantic patterns, wording, sentence flow, and overall writing style.

### Strength
It understands meaning and context better than simple statistics
### limitations
Formal human writing and edited AI writing can sometimes appear similar.

---

## Signal 2-Stylometric Heuristics

The second detection signal measures structural characteristics of the text. The metrics used sentence length variance, vocabulary diversity, punctuation density. These measurments are combined into a stylometric score between 0 and 1.

### strength
Provides an independent structural signal that does not rely on another AI model.

### limitation
Poetry, creative writing, or very short submission may produce unreliable measurements.


# Confidence Scoring 

The final confidence score combines both detection signals.

Final score = 70% Groq score + 30% stylometric Score

0.00-0.39 = likely human
0.40-0.69 = uncertain
0.70- 1 = likely AI

## Example Results

### Human Example

Input: "Yesterday, I went to mc donalds and ate tons of burgers!"
Confidence: 0.32
Result: Likely human

### AI Example

input : "Artificial intelligence represents a transformative shift in mordern society..."
confidence: 0.7
result: likely_ai

This content shows strong signs of being AI-generated. This label is based on multiple detection signals and may be appealed by the creator.


# Transparency Labels


## High-confidence AI 
"This content shows strong signs of being AI-generated. This label is based on multiple detection signals and may be appealed by the creator."


## High-confidence Human 
"This content shows strong signs of being human-written. Detection systems are not perfect, but this submission did not show strong AI generated patterns."

## Uncertain 
"This content could not be confidently classified as AI-generated or human-written. Because the result is uncertain, no strong attribution claim is being made".

# Appeals WorkFlow
Creator can challenge a classification by submitting:
-content_id
-creator_reasoning

The system:
-updates the submission statusto **under_review**
-stores the appeal in the audit log
-returns a confirmation response

Automatic reclassification is intentionally not peformed

# Audit Log
Every submission records:
- timestamp
- content ID
- creator ID
- attribution
- confidence
- Groq score
- stylometric score
- reasoning 
- status

Appeals are also logged with:
- timestamp
- content ID
- creator reasoning
- updated status

#Rate Limiting
the submission endpoints use Flask-Limiter
Limits:
10 request per minute
100 request per day

### Reasoning
A normal creator is not likely to submit more than 10 pieces of writing per minute.

# known Limitations
Some content types remain difficult to classify

Examples includes
-highly edited AI writing
-formal academic writing
-very short text

Future versions could improve the peformance by using additional detection signals and larger evaluation datasets

# Technologies Used
- python
- Flask
- Groq API
- FLask-Limiter
- Python-dotenv
- JSON
- Regular Expression

# AI Usage

## Example 1

AI was used to generate the initial Flask structure and endpoint layout. After generation, I modified the code to:
- intergrate Groq
- implement audit logging
- combine multiple detection signals
- add transparency labels

## Example 2
AI Assisted wtih confidence scoring logic and stylometric analysis

I reviewed and adjusted the generated code to match my planning documents and project requirements before intergraitng it into the final system

# Spec Reflection
scheming and writing the planning document before coding made the implementation much easier because the API endpoints, confidence threshold, and architecture were already defined before development began. thus it allowed the project to be breaked down into smaller pieces. Something that differed from the original plan was the Groq and the Stylometric signals so the final classification produced would be more meaninful result.