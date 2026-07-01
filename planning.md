# Provenance Guard Planning
## Architecture
Provenance Guard is a backend system that checks whether a submitted text is likely AI-genearted, likely human-written, or uncertain. A creator submits text through the /submit endpoint. The system runs two detection signals, combines their scores into one confidence score, chooses a transparency label, saves the decision in an audit log, and returns to the platform

Submission Flow
User submits text
      |
      v
POST /submit
      |
      v
Validate text + creator_id
      |
      v
Signal 1: Groq LLM classification
      |
      v
Signal 2: Stylometric heuristics
      |
      v
Confidence scoring
      |
      v
Transparency label
      |
      v
Audit log
      |
      v
JSON response to user

Appeal Flow
Creator disagrees with result
      |
      v
POST /appeal
      |
      v
Find original content_id
      |
      v
Save creator reasoning
      |
      v
Update status to "under_review"
      |
      v
Write appeal to audit log
      |
      v
Return appeal confirmation

## Detection Signals
Signal 1: Groq LLM classification
This signal will use Groq to judge whether the submitted text appears Ai-generated or human written. It measures the overal style, flow, phrasing, and semantic patterns of the text. 

A score closer to 1.0 means the LLM thinks the text is more likely AI generated. A score closer to 0.0 means the text seems more likely human written

Signal 2: Stylometric Heuristics
This signal uses Python calculations to measure structural patterns in the text.It checks Sentence length variance, Vocabulary diversity, Punctuation density.

A score closer to 1.0 means the text structurally looks more AI generated. A score closer to 0.0 means it more likely to be a human.
## Confidence Scoring and Uncertainty
The final confidence scores combines both signals
Final AI score = 70% Groq LLM score + 30% stylometric score
I choose these percentages because Groq will be more accurate thus it holds a higher weight
Score Meaning
0.00-0.39 = likely human
0.40-0.69 = uncertain
0.70-1.00 = likely AI generated

The system will only use a high confidence AI label when the score is at least 0.70

## Transparency Labels
High-confidence AI -"This content shows strong signs of being AI-generated. This label is based on multiple detection signals and may be appealed by the creator."

High-confidence Human -"This content shows strong signs of being human-written. Detection systems are not perfect, but this submission did not show strong AI generated patterns."

Uncertain -"This content could not be confidently classified as AI-generated or human-written. Because the result is uncertain, no strong attribution claim is being made".

## Appeals Workflow
A creator can submit an appeal if they believe their content was misclassified

The crator must provide"
1. content_id
2. creator_reasoning

When an appeal is recieved, the system will:
1. find the orginal submission
2. save the creator's explanation
3. change the content status from classified to under_review.
4. Add an appeal entry to the audit log.
5. return a confirmation response

The system will not automatically reclassify the content. A human reviewer would read the original decision, confidence score, signal scores, and creator reasoning

Audit Log

Every decision will be saved in a structured audit log
Each submission log entry should include:

{
  "event_type": "classification",
  "content_id": "unique-id",
  "creator_id": "test-user-1",
  "timestamp": "date-time",
  "attribution": "likely_ai",
  "confidence": 0.82,
  "llm_score": 0.86,
  "stylometric_score": 0.76,
  "status": "classified"
}

Each appeal log entry should include:

{
  "event_type": "appeal",
  "content_id": "unique-id",
  "timestamp": "date-time",
  "creator_reasoning": "I wrote this myself.",
  "status": "under_review"
}

Rate Limiting 
the /submit endpoint will use Flask-Limiter.

Chosen limit:
10 submission per minute
100 submissions per day

Reasoning: A normal creator does not need more then 10 pieces of writing per minute. The daily limit also prevents someone from over flooding the system.
## Edge Cases

Edge Case 1: formal human writing
A human-written academic paragraph may look polished and structured, which could make both signals score it as AI-generated. which the appeal workflow helps protect creators in this situation
Edge Case 2: Very Short Text
Very short submissions may not have enough information for either singal to make a reliable decision. 
## AI Tool Plan
AI Tool Plan

Milestone 3: Submission Endpoint + first Signal
I will provide the AI tool with
1. Architecture section
2. API endpoint section
3. Groq LLM signal section
I will ask it to generate
Flask App skeleton,/submit route, Groq classification function, Basic audit logging,/log route.
I will verify it myself by running the flask APP, sending a curl request, checking that the response includes content_id, attribution, confidence, label, and signal score, checking that /log returns structured entries

Milestone 4: Second Signal + confidence scoring
I will provide the AI tool with:
1. Detection signals section
2. Confidence scoring section
3. Edge cases section

I will ask it to generate stylometricc scoring function, confidence scoring functin, logic for likely ai, likely human, and uncertain results. Additionally I will test it myself by verifying Ai-generated text, human written text, formal human writing, lightly editied AI-style writing.
Milestone 5: Production Layer
I will provide the AI tool with:
1. Transparency labels section
2. Appeals workflow section
3. Rate limiting section
4. Audit log section

I will ask it to generate lable generation function,/appeal endpoint, Flask-limiter setup, and compleete audit log updates. I will verify them myself by confirming all three labels can appear, submiiting an appeal and checking its status changes, checking /log for classification and appeal entries, and testing rate limiting until a 429 response appears.