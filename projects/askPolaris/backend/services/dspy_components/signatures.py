"""
DSPy signatures for AI service components.
"""
import dspy


class ClassifyQuerySpecificity(dspy.Signature):
    """Classify whether a user's question is generic or specific.
    
    Generic questions lack context and could apply to many different systems/products.
    Examples: "how do I reset my password?", "help with login", "software not working"
    
    Specific questions mention particular systems, products, or provide clear context.
    Examples: "reset my BlackBerry password", "Outlook won't sync emails", "Chrome crashes on startup"
    """
    
    question = dspy.InputField()
    specificity = dspy.OutputField(desc="Either 'Generic' or 'Specific'")
    reasoning = dspy.OutputField(desc="Brief explanation of why this question is generic or specific")


class DetectProductsAndSystems(dspy.Signature):
    """Identify specific products, systems, applications, or technologies mentioned in a question.
    
    Look for:
    - Software applications (Outlook, Chrome, Excel, Teams, etc.)
    - Operating systems (Windows, macOS, Linux, iOS, Android)
    - Hardware brands (Dell, HP, Apple, Lenovo, BlackBerry)
    - Services (Office 365, Gmail, VPN, etc.)
    
    Return 'none' if no specific products/systems are mentioned.
    """
    
    question = dspy.InputField()
    products_found = dspy.OutputField(desc="Comma-separated list of products/systems found, or 'none' if no specific ones mentioned")
    confidence = dspy.OutputField(desc="High, Medium, or Low confidence in the detection")


class AssessDocumentQueryRelevance(dspy.Signature):
    """Assess if a document is highly relevant to a user's question.
    
    Focus on whether the document addresses the core subject matter and could help the user.
    Consider both exact matches and related helpful information.
    
    Examples of RELEVANT matches:
    - User asks "reset my BlackBerry password" → Document about "BlackBerry password reset" = RELEVANT (exact match)
    - User asks "reset my BlackBerry" → Document about "BlackBerry password reset" = RELEVANT (likely what they need)
    - User asks "BlackBerry not working" → Document about "BlackBerry troubleshooting" = RELEVANT (addresses the problem)
    - User asks "install Office" → Document about "Office installation" = RELEVANT (exact match)
    
    Mark as highly relevant if:
    1. The product/system matches AND
    2. The document provides information that would help solve the user's problem OR
    3. The document addresses the same general area even if not exactly the same action
    
    Be inclusive rather than exclusive - if a document could reasonably help the user, mark it as relevant.
    Only mark as NOT relevant if the document is clearly about a different product/system or completely unrelated topic.
    """
    
    question = dspy.InputField(desc="The user's question.")
    document_title = dspy.InputField(desc="The title of the document.")
    document_content_snippet = dspy.InputField(desc="A snippet of the document's content.")
    
    is_highly_relevant = dspy.OutputField(desc="True if the document directly and accurately answers the user's question, False otherwise.")
    reasoning = dspy.OutputField(desc="A brief explanation for the relevance decision.")


class AssessQuestionWithRAG(dspy.Signature):
    """Assess whether a question needs clarification considering available documentation.
    
    KEY PRINCIPLE: If no highly relevant documents are found, DON'T ask for clarification - just proceed with general guidance.
    
    For generic questions like 'how do I reset my password?':
    - If there are specific documents that actually match (e.g., BlackBerry password reset for "BlackBerry password"), use them
    - If documents exist but don't match the action (e.g., BlackBerry password reset for "reset BlackBerry device"), treat as no relevant docs
    - If no relevant documents exist, proceed with general guidance (NO clarification needed)
    
    For specific questions like 'how do I reset my BlackBerry device?':
    - If matching documents exist for the exact action, proceed without clarification
    - If documents exist for related but different actions (password vs device reset), treat as no relevant docs and proceed with general guidance
    - If no documents exist, proceed with general guidance (NO clarification needed)
    
    IMPORTANT: Only ask for clarification when:
    1. The question is somewhat generic AND
    2. Multiple highly relevant documents exist that could match different interpretations AND
    3. Clarification would help choose between good options
    
    Do NOT ask for clarification when no good documents are available - just provide general guidance.
    """
    
    question = dspy.InputField()
    has_relevant_docs = dspy.InputField(desc="True if highly relevant documentation was found that actually matches the user's question, False otherwise")
    doc_specificity = dspy.InputField(desc="Description of how specific the found documents are (e.g., 'BlackBerry-specific', 'iPhone-specific', 'general password reset')")
    
    needs_clarification = dspy.OutputField(desc="True if clarification is needed, False if the question can proceed")
    reasoning = dspy.OutputField(desc="Brief explanation of the decision")
    clarifying_question = dspy.OutputField(desc="If clarification is needed, what specific question to ask. Empty if no clarification needed.")


class GenerateClarifyingQuestion(dspy.Signature):
    """Generate a friendly, simple, and very concise clarifying question. Ask for only the ONE most important piece of missing information. The question MUST be a single, short sentence. Do not ask for multiple pieces of information."""
    
    question = dspy.InputField()
    missing_info = dspy.InputField()
    clarifying_question = dspy.OutputField()


class ClassifyReply(dspy.Signature):
    """Given a conversation snippet, classify the user's latest reply.
    The user was asked a clarifying question about their original problem.
    The valid classifications are:
    - 'IS_AN_ANSWER': The user is directly answering the clarifying question.
    - 'IS_A_NEW_QUESTION': The user is ignoring the question and asking a completely new one.
    - 'IS_UNRELATED_STATEMENT': The user is saying something else entirely (e.g., a comment, a greeting, gibberish)."""

    original_question = dspy.InputField(desc="The user's original vague question.")
    clarifying_question = dspy.InputField(desc="The specific question the bot asked for more details.")
    user_reply = dspy.InputField(desc="The user's most recent message.")
    
    classification = dspy.OutputField(desc="One of: IS_AN_ANSWER, IS_A_NEW_QUESTION, IS_UNRELATED_STATEMENT")


class DetectContextDependency(dspy.Signature):
    """Determine if a question requires context from previous conversation to be understood properly.
    Context-dependent questions are follow-ups that reference previous topics, steps, or ask for more details."""
    
    question = dspy.InputField(desc="The user's current question.")
    is_context_dependent = dspy.OutputField(desc="True if the question needs previous conversation context, False otherwise.")


class ExtractKeyTopics(dspy.Signature):
    """Extract the main IT-related topics and entities from a conversation history.
    Focus on technical terms, systems, procedures, and specific problems mentioned."""
    
    conversation_summary = dspy.InputField(desc="Summary of recent user messages in the conversation.")
    key_topics = dspy.OutputField(desc="List of 3-5 main IT topics, separated by spaces (e.g., 'cac encryption email key').")


class ExtractDocumentReferences(dspy.Signature):
    """Extract document names and file references from assistant responses.
    Look for any files, documents, or resources that were mentioned or used."""
    
    assistant_responses = dspy.InputField(desc="Recent assistant messages that may contain document references.")
    document_names = dspy.OutputField(desc="List of document names found, separated by commas. Return 'none' if no documents found.")


class BuildContextualQuery(dspy.Signature):
    """Create an enhanced search query by combining the original context with a follow-up question.
    For context-dependent questions, merge relevant background information with the current question."""
    
    original_context = dspy.InputField(desc="Key topics and context from the original conversation.")
    current_question = dspy.InputField(desc="The user's current follow-up question.")
    enhanced_query = dspy.OutputField(desc="An improved search query that combines context with the current question.")


class ClassifyITQuestion(dspy.Signature):
    """Classify whether a user's question or request is related to IT support.
    
    IT-related questions include:
    - Technology problems (hardware, software, devices, networks)
    - Technical support requests (setup, configuration, troubleshooting)
    - Digital tools and applications (email, browsers, office software)
    - System issues (login problems, access issues, performance)
    - File analysis or document review requests
    - Device-specific questions (resetting, configuring any tech device)
    
    Consider context like file uploads - "analyze this" with a technical file should be IT-related.
    Be inclusive rather than exclusive - when in doubt, classify as IT-related.
    """
    
    question = dspy.InputField(desc="The user's question or request")
    has_file_attachment = dspy.InputField(desc="True if the user uploaded a file, False otherwise")
    is_it_related = dspy.OutputField(desc="True if this is an IT support question, False otherwise")
    reasoning = dspy.OutputField(desc="Brief explanation of why this is or isn't IT-related")


class GenerateConversationTitle(dspy.Signature):
    """Generate a concise, descriptive title for a chat conversation based on the user's question and AI response.
    The title should be 3-8 words that capture the main topic or problem being discussed."""
    
    user_question = dspy.InputField(desc="The user's initial question or message.")
    ai_response = dspy.InputField(desc="The AI's response to the user's question.")
    title = dspy.OutputField(desc="A concise title (3-8 words) that summarizes the conversation topic.")