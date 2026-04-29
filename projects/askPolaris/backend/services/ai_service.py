# from clients.azure_openai import AzureOpenAIClient
# from clients.azure_search import AzureSearchClient
# import logging
# import json
# import time
# from datetime import datetime
# import os
# from run import sql_service
# from models.user import User
# from services.rag_service import RAGService
# import dspy
# from config import (
#     AZURE_OPENAI_ENDPOINT,
#     AZURE_OPENAI_API_KEY,
#     AZURE_OPENAI_DEPLOYMENT_NAME,
#     AZURE_OPENAI_API_VERSION,
# )

# class AssessQuestion(dspy.Signature):
#     """Assess the user's question for clarity and completeness.
#     If the question is clear and actionable, respond with 'Clear'.
#     If the question is vague or missing context, respond with 'Vague' and suggest what's missing."""
    
#     question = dspy.InputField()
#     assessment = dspy.OutputField(desc="Either 'Clear' or 'Vague'.")
#     missing_info = dspy.OutputField(desc="If vague, describe the missing information.")

# class GenerateClarifyingQuestion(dspy.Signature):
#     """Generate a friendly, simple, and very concise clarifying question. Ask for only the ONE most important piece of missing information. The question MUST be a single, short sentence. Do not ask for multiple pieces of information."""
#     # """Generate a friendly, single, clarifying question to ask the user to get the missing information."""
    
#     question = dspy.InputField()
#     missing_info = dspy.InputField()
#     clarifying_question = dspy.OutputField()

# class ClassifyReply(dspy.Signature):
#     """Given a conversation snippet, classify the user's latest reply.
#     The user was asked a clarifying question about their original problem.
#     The valid classifications are:
#     - 'IS_AN_ANSWER': The user is directly answering the clarifying question.
#     - 'IS_A_NEW_QUESTION': The user is ignoring the question and asking a completely new one.
#     - 'IS_UNRELATED_STATEMENT': The user is saying something else entirely (e.g., a comment, a greeting, gibberish)."""

#     original_question = dspy.InputField(desc="The user's original vague question.")
#     clarifying_question = dspy.InputField(desc="The specific question the bot asked for more details.")
#     user_reply = dspy.InputField(desc="The user's most recent message.")
    
#     classification = dspy.OutputField(desc="One of: IS_AN_ANSWER, IS_A_NEW_QUESTION, IS_UNRELATED_STATEMENT")

# class DetectContextDependency(dspy.Signature):
#     """Determine if a question requires context from previous conversation to be understood properly.
#     Context-dependent questions are follow-ups that reference previous topics, steps, or ask for more details."""
    
#     question = dspy.InputField(desc="The user's current question.")
#     is_context_dependent = dspy.OutputField(desc="True if the question needs previous conversation context, False otherwise.")

# class ExtractKeyTopics(dspy.Signature):
#     """Extract the main IT-related topics and entities from a conversation history.
#     Focus on technical terms, systems, procedures, and specific problems mentioned."""
    
#     conversation_summary = dspy.InputField(desc="Summary of recent user messages in the conversation.")
#     key_topics = dspy.OutputField(desc="List of 3-5 main IT topics, separated by spaces (e.g., 'cac encryption email key').")

# class ExtractDocumentReferences(dspy.Signature):
#     """Extract document names and file references from assistant responses.
#     Look for any files, documents, or resources that were mentioned or used."""
    
#     assistant_responses = dspy.InputField(desc="Recent assistant messages that may contain document references.")
#     document_names = dspy.OutputField(desc="List of document names found, separated by commas. Return 'none' if no documents found.")

# class BuildContextualQuery(dspy.Signature):
#     """Create an enhanced search query by combining the original context with a follow-up question.
#     For context-dependent questions, merge relevant background information with the current question."""
    
#     original_context = dspy.InputField(desc="Key topics and context from the original conversation.")
#     current_question = dspy.InputField(desc="The user's current follow-up question.")
#     enhanced_query = dspy.OutputField(desc="An improved search query that combines context with the current question.")

# class ClarificationModule(dspy.Module):
#     def __init__(self):
#         super().__init__()
#         self.assess_question = dspy.Predict(AssessQuestion)
#         self.generate_question = dspy.Predict(GenerateClarifyingQuestion)

#     def forward(self, question):
#         assessment = self.assess_question(question=question)

#         if "Vague" in assessment.assessment:
#             # If the question is vague, generate a clarifying question
#             clarification = self.generate_question(question=question, missing_info=assessment.missing_info)
#             return clarification.clarifying_question
        
#         # If the question is clear, proceed
#         return None

# class ReplyClassifier(dspy.Module):
#     def __init__(self):
#         super().__init__()
#         self.classify = dspy.Predict(ClassifyReply)

#     def forward(self, original_question, clarifying_question, user_reply):
#         classification = self.classify(
#             original_question=original_question,
#             clarifying_question=clarifying_question,
#             user_reply=user_reply
#         )
#         return classification.classification

# class ContextAnalyzer(dspy.Module):
#     def __init__(self):
#         super().__init__()
#         self.detect_dependency = dspy.Predict(DetectContextDependency)
#         self.extract_topics = dspy.Predict(ExtractKeyTopics)
#         self.extract_docs = dspy.Predict(ExtractDocumentReferences)
#         self.build_query = dspy.Predict(BuildContextualQuery)

#     def is_context_dependent(self, question):
#         result = self.detect_dependency(question=question)
#         return result.is_context_dependent.lower() in ['true', 'yes', '1']

#     def get_key_topics(self, conversation_history):
#         if not conversation_history:
#             return []
        
#         # Summarize recent user messages
#         user_messages = []
#         for i in range(max(0, len(conversation_history) - 8), len(conversation_history)):
#             msg = conversation_history[i]
#             if msg.get("role") == "user":
#                 user_messages.append(msg.get("content", ""))
        
#         if not user_messages:
#             return []
        
#         conversation_summary = " ".join(user_messages)
#         result = self.extract_topics(conversation_summary=conversation_summary)
        
#         # Parse the topics
#         topics = [topic.strip() for topic in result.key_topics.split() if topic.strip()]
#         return topics[:5]  # Return up to 5 topics

#     def get_previous_documents(self, conversation_history):
#         if not conversation_history:
#             return []
        
#         # Get recent assistant messages
#         assistant_messages = []
#         for i in range(max(0, len(conversation_history) - 8), len(conversation_history)):
#             msg = conversation_history[i]
#             if msg.get("role") == "assistant":
#                 assistant_messages.append(msg.get("content", ""))
        
#         if not assistant_messages:
#             return []
        
#         assistant_responses = " ".join(assistant_messages)
#         result = self.extract_docs(assistant_responses=assistant_responses)
        
#         if result.document_names.lower() == 'none':
#             return []
        
#         # Parse the document names
#         docs = [doc.strip() for doc in result.document_names.split(',') if doc.strip()]
#         return docs[:3]  # Return up to 3 documents

#     def build_enhanced_query(self, original_context, current_question):
#         result = self.build_query(
#             original_context=original_context,
#             current_question=current_question
#         )
#         return result.enhanced_query

# class AIService:
#     # Configure logging
#     logging.basicConfig(
#         level=logging.INFO,
#         format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
#         handlers=[
#             logging.FileHandler("ai_service.log"),
#             logging.StreamHandler()
#         ]
#     )
#     logger = logging.getLogger("ai_service")

#     # Ensure logs directory exists
#     os.makedirs("logs", exist_ok=True)

#     def __init__(self):
#         # Initialize clients
#         self.azure_client = AzureOpenAIClient()
#         self.search_client = AzureSearchClient()
        
#         # Create the DSPy LM object but do not configure it globally
#         self.llm = dspy.LM(
#             f"azure/{AZURE_OPENAI_DEPLOYMENT_NAME}",
#             api_key=AZURE_OPENAI_API_KEY,
#             api_base=AZURE_OPENAI_ENDPOINT,
#             api_version=AZURE_OPENAI_API_VERSION,
#         )
        
#         self.clarification_module = ClarificationModule()
#         self.reply_classifier = ReplyClassifier()
#         self.context_analyzer = ContextAnalyzer()

#     def is_greeting(self, question: str) -> bool:
#         """Checks if the user's message is a common greeting."""
#         greetings = [
#             "hi", "hello", "hey", "heya", "yo", "greetings",
#             "good morning", "good afternoon", "good evening", "howdy"
#         ]
#         # Check for exact matches after cleaning up the string
#         cleaned_question = question.lower().strip("!?. ")
#         return cleaned_question in greetings

#     def is_it_issue(self, question: str) -> bool:
#         it_keywords = [
#             "vpn", "printer", "password", "network", "server", "install", "computer",
#             "error", "setup", "config", "connect", "wifi", "software", "hardware",
#             "laptop", "desktop", "monitor", "keyboard", "mouse", "device", "driver",
#             "update", "upgrade", "security", "malware", "virus", "firewall", "router",
#             "modem", "internet", "email", "account", "login", "system", "boot", "crash",
#             "freeze", "slow", "performance", "backup", "restore", "data", "file", "folder",
#             "application", "program", "windows", "mac", "linux", "ios", "android", "apple",
#             "log in", "sign in", "authentication", "credentials", "access", "permission",
#             "sync", "cloud", "storage", "database", "browser", "chrome", "firefox", "safari",
#             "office", "excel", "word", "powerpoint", "teams", "outlook", "onedrive", "sharepoint"
#         ]
#         return any(k.lower() in question.lower() for k in it_keywords)

#     def get_user_profile(self, user_id: str):
#         """
#         Retrieve user profile data for personalization
#         """
#         try:
#             session = sql_service.SessionLocal()
#             user = session.query(User).filter_by(UserID=user_id).first()
#             return user
#         except Exception as e:
#             AIService.logger.error(f"Error retrieving user profile: {e}")
#             return None
#         finally:
#             session.close()

#     def get_cohort_data(self, user_id: str, issue_category: str = None):
#         """
#         Retrieve data about similar users and their interaction history
#         """
#         try:
#             session = sql_service.SessionLocal()
#             user = session.query(User).filter_by(UserID=user_id).first()
            
#             if not user:
#                 return []
                
#             # Find users with similar characteristics
#             similar_users = session.query(User).filter_by(
#                 Organization=user.Organization,
#                 Job_Title=user.Job_Title
#             ).limit(5).all()
            
#             # Get IDs of similar users excluding the current user
#             similar_user_ids = [u.UserID for u in similar_users if u.UserID != user_id]
            
#             # Here you would query your chat/ticket history for these users
#             # For now, returning just the similar user IDs as a placeholder
#             return similar_user_ids
#         except Exception as e:
#             AIService.logger.error(f"Error retrieving cohort data: {e}")
#             return []
#         finally:
#             session.close()

#     def analyze_history(self, conversation_history):
#         """
#         Analyze past conversation to inform personalization
#         """
#         if not conversation_history:
#             return {}
        
#         # Count questions by category
#         categories = {
#             "network": ["wifi", "internet", "connect", "network", "router"],
#             "software": ["install", "software", "program", "app", "download"],
#             "hardware": ["print", "hardware", "device", "monitor", "keyboard"],
#             "security": ["password", "account", "login", "credentials"]
#         }
        
#         category_counts = {cat: 0 for cat in categories}
        
#         # Analyze user messages
#         for message in conversation_history:
#             if message.get("role") == "user":
#                 content = message.get("content", "").lower()
#                 for cat, keywords in categories.items():
#                     if any(keyword in content for keyword in keywords):
#                         category_counts[cat] += 1
        
#         # Find primary interests based on frequency
#         primary_interests = sorted(category_counts.items(), key=lambda x: x[1], reverse=True)
        
#         # Calculate complexity level based on past interactions
#         complexity_indicators = [
#             "technical", "advanced", "code", "script", "configure", 
#             "setting", "registry", "terminal", "command line"
#         ]
        
#         complexity_score = 0
#         message_count = 0
        
#         for message in conversation_history:
#             if message.get("role") == "user":
#                 content = message.get("content", "").lower()
#                 message_count += 1
#                 for indicator in complexity_indicators:
#                     if indicator in content:
#                         complexity_score += 1
        
#         avg_complexity = complexity_score / max(message_count, 1)
        
#         return {
#             "primary_interests": primary_interests[:2],  # Top 2 interests
#             "complexity_score": avg_complexity,
#             "message_count": message_count
#         }

#     def create_personalized_prompt(self, user_profile, conversation_analysis, persona):
#         """
#         Create a personalized system prompt based on user profile and conversation history
#         """
#         if not user_profile:
#             return ""
        
#         # Basic profile information
#         profile_context = f"The user is {user_profile.Name}, who works as a {user_profile.Job_Title} at {user_profile.Organization}."
        
#         # Add skills and experience if available
#         if user_profile.Skills:
#             profile_context += f" They have skills in: {user_profile.Skills}."
#         if user_profile.Job_Experience:
#             profile_context += f" Their job experience includes: {user_profile.Job_Experience}."
#         if user_profile.Education:
#             profile_context += f" Their educational background is: {user_profile.Education}."
        
#         # Add information about conversation history if available
#         if conversation_analysis:
#             if conversation_analysis.get("primary_interests"):
#                 interests = [i[0] for i in conversation_analysis["primary_interests"]]
#                 profile_context += f" Based on past conversations, they frequently ask about: {', '.join(interests)}."
            
#             if conversation_analysis.get("message_count", 0) > 5:
#                 profile_context += " They have had several conversations with the system already."
        
#         return profile_context

#     def ask_polaris(
#         self,
#         question: str,
#         persona: str = None,
#         conversation_history = None,
#         user_id: str = None,
#         learning_style: str = None,
#         session_id: str = None,     # ← for session-based file search
#         immediate_file_content: dict = None,  # ← NEW: for same-request file analysis
#         mock: bool = False,          # ← existing parameter
#         stream: bool = False         # ← NEW: streaming parameter
#     ):
#         start_time = time.time()
#         internal_session_id = f"{datetime.now().strftime('%Y%m%d%H%M%S')}_{hash(question)%10000:04d}"
#         self.logger.info(f"Question received [Session: {internal_session_id}]: '{question[:100]}...' " +
#                          f"(Persona: {persona}, UserID: {user_id}, LearningStyle: {learning_style}, " +
#                          f"ChatSession: {session_id}, Mock: {mock})")

#         if conversation_history is None:
#             conversation_history = []

#         # Get session state from database
#         session = None
#         current_state = "AWAITING_INITIAL_PROMPT"
#         if session_id:
#             from run import sql_service
#             from models.chat_session import ChatSession
#             db = sql_service.SessionLocal()
#             try:
#                 session = db.query(ChatSession).filter_by(SessionID=session_id).first()
#                 if session:
#                     current_state = session.State
#                     print(f"🔍 [DEBUG] Retrieved session state: {current_state} for session {session_id}")
#                 else:
#                     print(f"⚠️ [DEBUG] No session found for session_id: {session_id}")
#             finally:
#                 db.close()
#         else:
#             print(f"🔍 [DEBUG] No session_id provided, using default state: {current_state}")

#         print(f"🎯 [DEBUG] State machine routing - Current state: {current_state}, Question: '{question[:50]}...'")

#         # State machine logic
#         if current_state == "AWAITING_INITIAL_PROMPT":
#             print(f"🚀 [DEBUG] Routing to handle_initial_prompt")
#             return self.handle_initial_prompt(
#                 question, session_id, conversation_history, user_id, persona, learning_style,
#                 immediate_file_content, mock, internal_session_id, stream
#             )
#         elif current_state == "AWAITING_CLARIFICATION":
#             print(f"🤔 [DEBUG] Routing to handle_clarification_response")
#             return self.handle_clarification_response(
#                 question, session_id, conversation_history, user_id, persona, learning_style,
#                 immediate_file_content, mock, internal_session_id, stream
#             )
#         else:  # CONVERSING or any other state
#             print(f"💬 [DEBUG] Routing to handle_follow_up_question")
#             return self.handle_follow_up_question(
#                 question, session_id, conversation_history, user_id, persona, learning_style,
#                 immediate_file_content, mock, internal_session_id, stream
#             )

#     def handle_initial_prompt(self, question, session_id, conversation_history, user_id, persona, 
#                             learning_style, immediate_file_content, mock, internal_session_id, stream=False):
#         """Handle the first message in a conversation."""
        
#         print(f"🚀 [DEBUG] handle_initial_prompt - Processing: '{question}'")
        
#         # Check for greetings first
#         if self.is_greeting(question):
#             print(f"👋 [DEBUG] Greeting detected: '{question}'")
#             if stream:
#                 def greeting_stream():
#                     yield "Hello! I am Polaris, your IT support assistant. How can I help you today?"
#                 return greeting_stream()
#             else:
#                 return "Hello! I am Polaris, your IT support assistant. How can I help you today?"
        
#         print(f"🔍 [DEBUG] Not a greeting, checking if IT-related...")
        
#         # Check if it's an IT-related question
#         if not self.is_it_issue(question):
#             print(f"❌ [DEBUG] Non-IT question detected: '{question}'")
#             response = ("I'm your IT support assistant. I can only answer questions related to IT topics such as "
#                         "computer problems, software, networks, and technical issues. Please ask me an IT-related question.")
#             self.logger.info(f"Non-IT question rejected [Session: {internal_session_id}]")
#             if stream:
#                 def rejection_stream():
#                     yield response
#                 return rejection_stream()
#             else:
#                 return response

#         print(f"✅ [DEBUG] IT-related question confirmed")

#         # Check if there's immediate file content or relevant content in knowledge base
#         has_immediate_file_content = bool(immediate_file_content)
#         has_relevant_rag_content = False
        
#         # Do a preliminary RAG search to check if we have relevant content
#         if not has_immediate_file_content:
#             print(f"🔍 [DEBUG] Doing preliminary RAG search to check for relevant content...")
#             try:
#                 # Do a quick search to see if there's relevant content
#                 if session_id:
#                     preliminary_results = self.search_client.search_combined(question, session_id=session_id)
#                 else:
#                     preliminary_results = self.search_client.search_semantic(question)
                
                # Check if we found any relevant content
#                 from services.rag_service import RAGService
#                 rag_service = RAGService()
#                 using_rag, docs = rag_service.process_search_results(preliminary_results, question, session_id=session_id, user_id=user_id)
#                 has_relevant_rag_content = using_rag and len(docs) > 0

                
#                 print(f"🔍 [DEBUG] Preliminary RAG search results: using_rag={using_rag}, docs_count={len(docs) if docs else 0}")
#             except Exception as e:
#                 print(f"⚠️ [DEBUG] Error in preliminary RAG search: {e}")
#                 has_relevant_rag_content = False

#         # Skip vague question detection if we have immediate files OR relevant RAG content
#         should_skip_vague_detection = has_immediate_file_content or has_relevant_rag_content
        
#         if not should_skip_vague_detection:
#             print(f"🤖 [DEBUG] No relevant content found, checking if question is vague using DSPy...")
#             with dspy.context(lm=self.llm):
#                 clarifying_question = self.clarification_module(question=question)
            
#             if clarifying_question:
#                 print(f"❓ [DEBUG] Vague question detected! Generated clarifying question: '{clarifying_question}'")
#                 # Update session state to AWAITING_CLARIFICATION
#                 print(f"🔄 [DEBUG] Updating session state to AWAITING_CLARIFICATION")
#                 self.update_session_state(session_id, "AWAITING_CLARIFICATION")
#                 self.logger.info(f"Vague question detected, asking: {clarifying_question}")
#                 if stream:
#                     def clarification_stream():
#                         yield clarifying_question
#                     return clarification_stream()
#                 else:
#                     return clarifying_question
#             else:
#                 print(f"✅ [DEBUG] Question is clear, no clarification needed")
#         else:
#             reason = "immediate file content" if has_immediate_file_content else "relevant RAG content found"
#             print(f"📎 [DEBUG] Skipping vague question check - {reason}")

#         # Question is clear, proceed with normal processing
#         print(f"🔄 [DEBUG] Updating session state to CONVERSING")
#         self.update_session_state(session_id, "CONVERSING")
#         print(f"🎯 [DEBUG] Proceeding to generate full answer")
#         return self.generate_full_answer(question, session_id, conversation_history, user_id, 
#                                        persona, learning_style, immediate_file_content, mock, internal_session_id, stream)

#     def handle_clarification_response(self, user_reply, session_id, conversation_history, user_id, 
#                                     persona, learning_style, immediate_file_content, mock, internal_session_id, stream=False):
#         """Handle user's response when we're awaiting clarification."""
        
#         print(f"🤔 [DEBUG] handle_clarification_response - Processing: '{user_reply}'")
#         print(f"🔍 [DEBUG] Conversation history length: {len(conversation_history)}")
        
#         # Get the original question from conversation history
#         # The original vague question should be the last user message before the current one
#         original_question = ""
#         clarifying_question = "the clarifying question I asked"  # Fallback description
        
#         # Look for the last user message in the conversation history
#         user_messages = [msg for msg in conversation_history if msg.get("role") == "user"]
#         print(f"🔍 [DEBUG] Found {len(user_messages)} user messages in history")
        
#         if user_messages:
#             original_question = user_messages[-1]["content"]
#             print(f"📝 [DEBUG] Original question identified: '{original_question}'")
#         else:
#             print(f"⚠️ [DEBUG] No user messages found in conversation history!")
        
#         # If we can't find the original question, treat this as a new conversation
#         if not original_question:
#             print(f"❌ [DEBUG] No original question found, treating as new initial prompt")
#             self.logger.info("No original question found in history, treating as new initial prompt")
#             self.update_session_state(session_id, "AWAITING_INITIAL_PROMPT")
#             return self.handle_initial_prompt(user_reply, session_id, conversation_history, user_id, 
#                                             persona, learning_style, immediate_file_content, mock, internal_session_id, stream)

#         print(f"🤖 [DEBUG] Calling DSPy classifier with:")
#         print(f"  - Original: '{original_question}'")
#         print(f"  - Clarifying: '{clarifying_question}'")
#         print(f"  - Reply: '{user_reply}'")

#         # Classify the user's reply
#         with dspy.context(lm=self.llm):
#             reply_classification = self.reply_classifier(
#                 original_question=original_question,
#                 clarifying_question=clarifying_question,
#                 user_reply=user_reply
#             )

#         print(f"🎯 [DEBUG] DSPy classification result: '{reply_classification}'")

#         if "IS_AN_ANSWER" in reply_classification:
#             print(f"✅ [DEBUG] Classification: User provided clarification - combining questions")
#             # User provided the info we asked for
#             combined_prompt = f"The user's problem is '{original_question}'. When asked for more details, they said '{user_reply}'."
#             print(f"📝 [DEBUG] Combined prompt: '{combined_prompt}'")
#             print(f"🔄 [DEBUG] Updating session state to CONVERSING")
#             self.update_session_state(session_id, "CONVERSING")
#             return self.generate_full_answer(combined_prompt, session_id, conversation_history, user_id,
#                                            persona, learning_style, immediate_file_content, mock, internal_session_id, stream)
        
#         elif "IS_A_NEW_QUESTION" in reply_classification:
#             print(f"🔄 [DEBUG] Classification: User asked new question - pivoting conversation")
#             # User asked a new question, pivot the conversation
#             self.logger.info("User asked a new question, pivoting conversation.")
#             print(f"🔄 [DEBUG] Updating session state to AWAITING_INITIAL_PROMPT")
#             self.update_session_state(session_id, "AWAITING_INITIAL_PROMPT")
#             return self.handle_initial_prompt(user_reply, session_id, conversation_history, user_id,
#                                             persona, learning_style, immediate_file_content, mock, internal_session_id, stream)
        
#         else:  # IS_UNRELATED_STATEMENT
#             print(f"❓ [DEBUG] Classification: Unrelated statement - guiding user back")
#             # User said something unrelated, gently guide them back
#             response = "I'm sorry, I didn't quite understand. To help with your original problem, could you please provide the information I asked for?"
#             if stream:
#                 def unrelated_stream():
#                     yield response
#                 return unrelated_stream()
#             else:
#                 return response

#     def is_context_dependent_question(self, question: str) -> bool:
#         """Check if the question needs context from previous conversation using DSPy."""
#         with dspy.context(lm=self.llm):
#             is_dependent = self.context_analyzer.is_context_dependent(question)
        
#         print(f"🔍 [DEBUG] DSPy context dependency analysis: '{question}' -> {is_dependent}")
#         return is_dependent

#     def extract_key_topics_from_conversation(self, conversation_history: list) -> list:
#         """Extract key topics and entities from recent conversation using DSPy."""
#         if not conversation_history:
#             return []
        
#         with dspy.context(lm=self.llm):
#             topics = self.context_analyzer.get_key_topics(conversation_history)
        
#         print(f"🔍 [DEBUG] DSPy extracted key topics: {topics}")
#         return topics

#     def build_contextual_search_query(self, current_question: str, conversation_history: list) -> str:
#         """Build a search query that includes context from recent conversation using DSPy."""
#         if not conversation_history:
#             return current_question
            
#         # Extract key topics from conversation
#         key_topics = self.extract_key_topics_from_conversation(conversation_history)
        
#         if key_topics:
#             # Build original context string
#             topics_str = " ".join(key_topics)
            
#             # Get the first user question for additional context  
#             first_user_question = ""
#             for msg in conversation_history:
#                 if msg.get("role") == "user":
#                     first_user_question = msg.get("content", "")
#                     break
            
#             original_context = f"{first_user_question} {topics_str}".strip()
            
#             # Use DSPy to build the enhanced query
#             with dspy.context(lm=self.llm):
#                 enhanced_query = self.context_analyzer.build_enhanced_query(original_context, current_question)
            
#             print(f"🔍 [DEBUG] DSPy enhanced search query: '{enhanced_query[:150]}...'")
#             print(f"🔍 [DEBUG] Original context: '{original_context[:100]}...'")
#             return enhanced_query
        
#         return current_question

#     def extract_previous_documents_from_conversation(self, conversation_history: list) -> list:
#         """Extract document names that were used in recent assistant responses using DSPy."""
#         if not conversation_history:
#             return []
        
#         with dspy.context(lm=self.llm):
#             docs = self.context_analyzer.get_previous_documents(conversation_history)
        
#         print(f"🔍 [DEBUG] DSPy extracted previous documents: {docs}")
#         return docs

#     def boost_search_results_with_previous_docs(self, results: dict, previous_docs: list, question: str = "") -> dict:
#         """Boost search results that match previously used documents."""
#         if not previous_docs or not results.get("combined_value"):
#             return results
            
#         print(f"🔍 [DEBUG] Boosting results for previous docs: {previous_docs}")
        
#         # Use DSPy to determine boost strength based on question type
#         with dspy.context(lm=self.llm):
#             is_context_dependent = self.context_analyzer.is_context_dependent(question)
        
#         # Apply different boost levels based on context dependency strength
#         question_lower = question.lower()
#         is_step_question = any(pattern in question_lower for pattern in ["step", "after step", "before step", "more steps"])
#         is_very_generic = len(question.split()) <= 4 and any(word in question_lower for word in ["more", "details", "what", "how", "any"])
        
#         # Very aggressive boosting for step questions and generic follow-ups
#         if is_step_question:
#             boost_multiplier = 5.0  # 500% boost for step-related questions
#             print(f"🎯 [DEBUG] Step question detected, using aggressive boost: {boost_multiplier}x")
#         elif is_very_generic and is_context_dependent:
#             boost_multiplier = 3.0  # 300% boost for generic context-dependent questions
#             print(f"🎯 [DEBUG] Generic context-dependent question detected, using strong boost: {boost_multiplier}x")
#         elif is_context_dependent:
#             boost_multiplier = 2.0  # 200% boost for context-dependent questions
#             print(f"🎯 [DEBUG] Context-dependent question detected, using medium boost: {boost_multiplier}x")
#         else:
#             boost_multiplier = 1.5  # 50% boost for normal questions
        
#         boosted_results = results.copy()
#         combined_docs = boosted_results.get("combined_value", [])
        
#         # Create a new list with boosted documents first
#         boosted_docs = []
#         regular_docs = []
        
#         for doc in combined_docs:
#             doc_name = doc.get("fileName", doc.get("file_name", ""))
#             is_match = False
            
#             # Check if this document matches any previously used document
#             for prev_doc in previous_docs:
#                 # More flexible matching
#                 prev_doc_clean = prev_doc.lower().replace('.pdf', '').replace('_safe', '').replace('-', ' ')
#                 doc_name_clean = doc_name.lower().replace('.pdf', '').replace('_safe', '').replace('-', ' ')
                
#                 if (prev_doc_clean in doc_name_clean or doc_name_clean in prev_doc_clean or 
#                     any(word in doc_name_clean for word in prev_doc_clean.split() if len(word) > 3)):
#                     is_match = True
#                     break
            
#             if is_match:
#                 # Apply the boost
#                 original_score = doc.get("@search.score", 0)
#                 doc["@search.score"] = original_score * boost_multiplier
#                 boosted_docs.append(doc)
#                 print(f"🎯 [DEBUG] Boosted document: {doc_name} (score: {original_score} → {doc['@search.score']:.2f})")
#             else:
#                 regular_docs.append(doc)
        
#         # Put boosted documents first, then regular documents
#         boosted_results["combined_value"] = boosted_docs + regular_docs
        
#         print(f"🔍 [DEBUG] Document prioritization: {len(boosted_docs)} boosted, {len(regular_docs)} regular")
#         return boosted_results

#     def handle_follow_up_question(self, question, session_id, conversation_history, user_id, 
#                                 persona, learning_style, immediate_file_content, mock, internal_session_id, stream=False):
#         """Handle follow-up questions in an ongoing conversation."""
        
#         print(f"💬 [DEBUG] handle_follow_up_question - Processing: '{question}'")
        
#         # Check if this is a context-dependent question
#         is_context_dependent = self.is_context_dependent_question(question)
#         print(f"🤔 [DEBUG] Is context-dependent question: {is_context_dependent}")
        
#         if is_context_dependent and conversation_history:
#             print(f"🔍 [DEBUG] Building contextual search query...")
#             # Create an enhanced search query that includes recent conversation context
#             contextual_search_query = self.build_contextual_search_query(question, conversation_history)
            
#             # Extract previously used documents for boosting
#             previous_docs = self.extract_previous_documents_from_conversation(conversation_history)
            
#             # Use the contextual query for RAG search, but keep original question for LLM
#             return self.generate_full_answer_with_contextual_search(
#                 question, contextual_search_query, session_id, conversation_history, 
#                 user_id, persona, learning_style, immediate_file_content, mock, internal_session_id,
#                 previous_docs, stream
#             )
#         else:
#             print(f"📝 [DEBUG] Standard follow-up question, proceeding normally")
#             # For non-context-dependent questions, proceed as normal
#             return self.generate_full_answer(question, session_id, conversation_history, user_id,
#                                            persona, learning_style, immediate_file_content, mock, internal_session_id, stream)

#     def update_session_state(self, session_id, new_state):
#         """Update the session state in the database."""
#         if not session_id:
#             print(f"⚠️ [DEBUG] update_session_state called with no session_id")
#             return
            
#         print(f"🔄 [DEBUG] Updating session {session_id} state to: {new_state}")
        
#         from run import sql_service
#         from models.chat_session import ChatSession
#         db = sql_service.SessionLocal()
#         try:
#             result = db.query(ChatSession).filter_by(SessionID=session_id).update({"State": new_state})
#             db.commit()
#             print(f"✅ [DEBUG] State update successful - {result} rows affected")
#         except Exception as e:
#             print(f"❌ [DEBUG] Error updating session state: {e}")
#             self.logger.error(f"Error updating session state: {e}")
#             db.rollback()
#         finally:
#             db.close()

#     def generate_full_answer(self, question, session_id, conversation_history, user_id, persona, 
#                            learning_style, immediate_file_content, mock, internal_session_id, stream=False):
#         """Generate the full answer using RAG and LLM."""
        
#         start_time = time.time()
        
#         # This is the existing logic from the original ask_polaris method
#         # 3. Semantic search (with optional file search) + immediate file processing
#         rag_service = RAGService()
        
#         # First, do the normal search
#         if session_id:
#             self.logger.info(f"Performing combined semantic search (docs + files) for [Session: {internal_session_id}]")
#             results = self.search_client.search_combined(question, session_id=session_id)
#         else:
#             self.logger.info(f"Performing general semantic search (docs only) for [Session: {internal_session_id}]")
#             results = self.search_client.search_semantic(question)
        
#         # Log search results for debugging
#         general_count = len(results.get("general", {}).get("value", []))
#         chatmedia_count = len(results.get("chatmedia", {}).get("value", []))
#         combined_count = len(results.get("combined_value", []))
#         value_count = len(results.get("value", []))
        
#         self.logger.info(f"Search results summary [Session: {internal_session_id}]: "
#                         f"general={general_count}, chatmedia={chatmedia_count}, "
#                         f"combined_value={combined_count}, value={value_count}")
        
#         # Add immediate file content if provided
#         if immediate_file_content:
#             self.logger.info(f"Adding immediate file content for same-request analysis [Session: {internal_session_id}]")
#             results = rag_service.add_immediate_file_to_results(results, immediate_file_content)
        
#         using_rag, docs = rag_service.process_search_results(results, question, session_id=session_id, user_id=user_id)

#         if using_rag:
#             user_content = rag_service.build_rag_prompt(results, question, session_id=session_id, user_id=user_id)
#             has_files = rag_service.has_uploaded_files(results)
#             file_count = len([d for d in docs if d.get("source_type") == "uploaded_file"])
#             doc_count = len([d for d in docs if d.get("source_type") != "uploaded_file"])
#             self.logger.info(f"RAG context found ({len(docs)} total: {doc_count} docs, {file_count} files) [Session: {internal_session_id}]")
#             self.logger.info(f"User content with RAG [Session: {internal_session_id}]: {user_content[:500]}...")
#         else:
#             user_content = question
#             self.logger.info(f"No RAG context found, using built-in knowledge [Session: {internal_session_id}]")
#             self.logger.info(f"User content without RAG [Session: {internal_session_id}]: {user_content}")

#         # 4. Build system_message
#         persona_map = {
#             "Beginner": (
#                 "Explain step by step in simple terms. Avoid technical jargon and define any technical terms you must use. "
#                 "Break down complex concepts into simple analogies. Assume the user has minimal technical knowledge. "
#                 "Focus on the most basic and accessible solutions first."
#             ),
#             "Intermediate": (
#                 "Use moderate technical terms but be concise. You can refer to standard IT concepts without extensive explanation. "
#                 "Provide more direct solutions and alternatives. Assume the user can follow technical instructions with some guidance. "
#                 "Balance depth with clarity."
#             ),
#             "Advanced": (
#                 "Use technical terminology and provide detailed solutions. You can assume the user has good technical knowledge. "
#                 "Provide more sophisticated approaches and explain technical concepts briefly. "
#                 "Balance comprehensive solutions with efficiency. Include alternative approaches when relevant."
#             )
#         }
#         persona_instr = persona_map.get(persona, persona_map["Intermediate"])
        
#         learning_style_adjustments = {
#             "Visual, Hands-on": "Always ask the user if they would like visual guidance before providing it (e.g., 'Would screenshots or diagrams be helpful for this?'). "
#                                   "When they confirm, describe solutions using visual references and diagrams. "
#                                   "Refer to UI elements, colors, and positions when giving instructions. Emphasize hands-on approaches, framing solutions in terms of practical actions to take and concrete steps to try.",
#             "Reading/writing, Hands-on": "Provide detailed written explanations with proper terminology and references to documentation when relevant. "
#                                          "Emphasize hands-on approaches, providing clear steps for practical application and encouraging active problem-solving."
#         }
#         learning_style_instr = learning_style_adjustments.get(learning_style, "")
#         if learning_style_instr:
#             persona_instr += f" {learning_style_instr}"

#         user_profile = None
#         if user_id:
#             user_profile = self.get_user_profile(user_id)
#         conversation_analysis = self.analyze_history(conversation_history)

#         cohort_data = []
#         if user_id:
#             issue_category = None
#             category_map = {
#                 "network": ["wifi", "internet", "connect", "network", "router"],
#                 "software": ["install", "software", "program", "app", "download"],
#                 "hardware": ["print", "hardware", "device", "monitor", "keyboard"],
#                 "security": ["password", "account", "login", "credentials"]
#             }
#             for cat, keywords in category_map.items():
#                 if any(keyword in question.lower() for keyword in keywords):
#                     issue_category = cat
#                     break
#             cohort_data = self.get_cohort_data(user_id, issue_category)

#         # Build system content
#         base_system_content = (
#             "You are an IT support assistant specialized in helping users with technical problems. " +
#             persona_instr +
#             "\n\nSTRICT GUIDELINES:\n"
#             "1. ONLY answer questions related to IT topics. If a question is not IT-related, politely redirect the conversation back to IT topics.\n"
#             "2. If you're uncertain about any aspect of the user's question or need more information to provide an accurate answer, ALWAYS ask follow-up questions to clarify.\n"
#             "3. When providing instructions, be specific and clear. Include all necessary steps in the correct order.\n"
#             "4. If you don't know the answer or aren't confident, acknowledge that and ask clarifying questions rather than making up information.\n"
#             "5. Stay focused on solving the user's IT problem efficiently.\n"
#             "6. For complex problems, consider breaking down your response into clear steps or sections."
#         )

#         if user_profile:
#             profile_context = self.create_personalized_prompt(user_profile, conversation_analysis, persona)
#             base_system_content += f"\n\nUSER CONTEXT: {profile_context}"

#         if cohort_data:
#             cohort_context = (
#                 f"\n\nThis issue is similar to problems faced by others in the user's organization with similar roles. "
#                 f"There are {len(cohort_data)} users with comparable profiles who have encountered similar issues."
#             )
#             base_system_content += cohort_context
            
#         system_content = rag_service.build_system_content(base_system_content, using_rag, results, question)

#         system_message = {
#             "role": "system",
#             "content": system_content
#         }
        
#         # Log system content for debugging (truncated)
#         self.logger.info(f"System content [Session: {internal_session_id}]: {system_content[-200:]}")

#         messages = [system_message]
#         if conversation_history:
#             messages.extend(conversation_history)
#         messages.append({"role": "user", "content": user_content})

#         # 5. Call AzureOpenAIClient with mock flag
#         temperature_map = {
#             "Beginner": 0.8,    # Increased from 0.7 for more detailed explanations
#             "Intermediate": 0.6, # Increased from 0.5 for more comprehensive responses  
#             "Advanced": 0.4     # Increased from 0.3 for more thorough technical details
#         }
#         temperature = temperature_map.get(persona, 0.6)  # Increased default from 0.5
#         if not using_rag:
#             temperature = min(temperature + 0.1, 0.9)

#         self.logger.info(f"Calling LLM with temperature {temperature}, mock={mock} [Session: {internal_session_id}]")
#         response = self.azure_client.generate_response(
#             messages,
#             temperature=temperature,
#             max_tokens=800,     # Keep at 800 for detailed responses
#             token_budget=6000,  # Increased further to accommodate full procedure content
#             mock=mock,
#             stream=stream
#         )

#         if stream:
#             # Handle streaming response
#             def stream_with_uncertainty_detection():
#                 full_answer = ""
#                 for chunk in response:
#                     full_answer += chunk
#                     yield chunk

                # After streaming is complete, check for uncertainty and add follow-up if needed
#                 uncertainty_phrases = [
#                     "i need more information", "could you provide more details",
#                     "i'm not sure", "i don't have enough information",
#                     "can you clarify", "need to know more", "please specify",
#                     "additional details would help", "could you elaborate"
#                 ]
#                 has_uncertainty = any(phrase in full_answer.lower() for phrase in uncertainty_phrases)

#                 if has_uncertainty:
#                     self.logger.info(f"Uncertainty detected in streaming response [Session: {internal_session_id}], generating follow-up questions")
#                     with dspy.context(lm=self.llm):
#                         followup_questions = self.clarification_module(question=question)
#                     if followup_questions:
#                         yield "\n\n" + followup_questions

#                 end_time = time.time()
#                 processing_time_ms = int((end_time - start_time) * 1000)
#                 self.logger.info(
#                     f"Streaming request completed in {processing_time_ms}ms [Session: {internal_session_id}]: "
#                     f"RAG={'Yes' if using_rag else 'No'}, FollowUp={'Yes' if has_uncertainty else 'No'}, "
#                     f"ChatSession={session_id}\n"
#                     f"User content (RAG prompt):\n{user_content}"
#                 )

#             return stream_with_uncertainty_detection()
#         else:
#             # Handle non-streaming response
#             answer = response
#             self.logger.info(f"Received LLM response of length {len(answer)} [Session: {internal_session_id}]")

#             # 6. Uncertainty detection
#             uncertainty_phrases = [
#                 "i need more information", "could you provide more details",
#                 "i'm not sure", "i don't have enough information",
#                 "can you clarify", "need to know more", "please specify",
#                 "additional details would help", "could you elaborate"
#             ]
#             has_uncertainty = any(phrase in answer.lower() for phrase in uncertainty_phrases)

#             if has_uncertainty:
#                 self.logger.info(f"Uncertainty detected [Session: {internal_session_id}], generating follow-up questions")
#                 with dspy.context(lm=self.llm):
#                     followup_questions = self.clarification_module(question=question)
#                 if followup_questions:
#                     answer = answer + "\n\n" + followup_questions

#             end_time = time.time()
#             processing_time_ms = int((end_time - start_time) * 1000)
#             self.logger.info(
#                 f"Request completed in {processing_time_ms}ms [Session: {internal_session_id}]: "
#                 f"RAG={'Yes' if using_rag else 'No'}, FollowUp={'Yes' if has_uncertainty else 'No'}, "
#                 f"ChatSession={session_id}\n"
#                 f"User content (RAG prompt):\n{user_content}"
#             )

#             return answer

#     def generate_full_answer_with_contextual_search(self, original_question, search_query, session_id, conversation_history, user_id, persona, 
#                            learning_style, immediate_file_content, mock, internal_session_id, previous_docs=None, stream=False):
#         """Generate the full answer using contextual RAG search but original question for LLM."""
        
#         start_time = time.time()
        
#         # Use the contextual search query for RAG search
#         rag_service = RAGService()
        
#         print(f"🔍 [DEBUG] Using contextual search query: '{search_query[:100]}...'")
#         if session_id:
#             self.logger.info(f"Performing contextual combined semantic search (docs + files) for [Session: {internal_session_id}]")
#             results = self.search_client.search_combined(search_query, session_id=session_id)
#         else:
#             self.logger.info(f"Performing contextual general semantic search (docs only) for [Session: {internal_session_id}]")
#             results = self.search_client.search_semantic(search_query)
        
#         # Boost search results with previously used documents
#         if previous_docs:
#             results = self.boost_search_results_with_previous_docs(results, previous_docs, original_question)
        
#         # Log search results for debugging
#         general_count = len(results.get("general", {}).get("value", []))
#         chatmedia_count = len(results.get("chatmedia", {}).get("value", []))
#         combined_count = len(results.get("combined_value", []))
#         value_count = len(results.get("value", []))
        
#         self.logger.info(f"Contextual search results summary [Session: {internal_session_id}]: "
#                         f"general={general_count}, chatmedia={chatmedia_count}, "
#                         f"combined_value={combined_count}, value={value_count}")
        
#         # Add immediate file content if provided
#         if immediate_file_content:
#             self.logger.info(f"Adding immediate file content for same-request analysis [Session: {internal_session_id}]")
#             results = rag_service.add_immediate_file_to_results(results, immediate_file_content)
        
#         using_rag, docs = rag_service.process_search_results(results, original_question, session_id=session_id, user_id=user_id)

#         if using_rag:
#             # Use original question for the RAG prompt, not the search query
#             user_content = rag_service.build_rag_prompt(results, original_question, session_id=session_id, user_id=user_id)
#             has_files = rag_service.has_uploaded_files(results)
#             file_count = len([d for d in docs if d.get("source_type") == "uploaded_file"])
#             doc_count = len([d for d in docs if d.get("source_type") != "uploaded_file"])
#             self.logger.info(f"Contextual RAG context found ({len(docs)} total: {doc_count} docs, {file_count} files) [Session: {internal_session_id}]")
#             self.logger.info(f"User content with contextual RAG [Session: {internal_session_id}]: {user_content[:500]}...")
#         else:
#             user_content = original_question
#             self.logger.info(f"No contextual RAG context found, using built-in knowledge [Session: {internal_session_id}]")
#             self.logger.info(f"User content without contextual RAG [Session: {internal_session_id}]: {user_content}")

#         # The rest is the same as generate_full_answer...
#         # Build system_message
#         persona_map = {
#             "Beginner": (
#                 "Explain step by step in simple terms. Avoid technical jargon and define any technical terms you must use. "
#                 "Break down complex concepts into simple analogies. Assume the user has minimal technical knowledge. "
#                 "Focus on the most basic and accessible solutions first."
#             ),
#             "Intermediate": (
#                 "Use moderate technical terms but be concise. You can refer to standard IT concepts without extensive explanation. "
#                 "Provide more direct solutions and alternatives. Assume the user can follow technical instructions with some guidance. "
#                 "Balance depth with clarity."
#             ),
#             "Advanced": (
#                 "Use technical terminology and provide detailed solutions. You can assume the user has good technical knowledge. "
#                 "Provide more sophisticated approaches and explain technical concepts briefly. "
#                 "Balance comprehensive solutions with efficiency. Include alternative approaches when relevant."
#             )
#         }
#         persona_instr = persona_map.get(persona, persona_map["Intermediate"])
        
#         learning_style_adjustments = {
#             "Visual, Hands-on": "Always ask the user if they would like visual guidance before providing it (e.g., 'Would screenshots or diagrams be helpful for this?'). "
#                                   "When they confirm, describe solutions using visual references and diagrams. "
#                                   "Refer to UI elements, colors, and positions when giving instructions. Emphasize hands-on approaches, framing solutions in terms of practical actions to take and concrete steps to try.",
#             "Reading/writing, Hands-on": "Provide detailed written explanations with proper terminology and references to documentation when relevant. "
#                                          "Emphasize hands-on approaches, providing clear steps for practical application and encouraging active problem-solving."
#         }
#         learning_style_instr = learning_style_adjustments.get(learning_style, "")
#         if learning_style_instr:
#             persona_instr += f" {learning_style_instr}"

#         user_profile = None
#         if user_id:
#             user_profile = self.get_user_profile(user_id)
#         conversation_analysis = self.analyze_history(conversation_history)

#         cohort_data = []
#         if user_id:
#             issue_category = None
#             category_map = {
#                 "network": ["wifi", "internet", "connect", "network", "router"],
#                 "software": ["install", "software", "program", "app", "download"],
#                 "hardware": ["print", "hardware", "device", "monitor", "keyboard"],
#                 "security": ["password", "account", "login", "credentials"]
#             }
#             for cat, keywords in category_map.items():
#                 if any(keyword in original_question.lower() for keyword in keywords):
#                     issue_category = cat
#                     break
#             cohort_data = self.get_cohort_data(user_id, issue_category)

#         # Build system content - add note about contextual follow-up
#         base_system_content = (
#             "You are an IT support assistant specialized in helping users with technical problems. " +
#             persona_instr +
#             "\n\nSTRICT GUIDELINES:\n"
#             "1. ONLY answer questions related to IT topics. If a question is not IT-related, politely redirect the conversation back to IT topics.\n"
#             "2. If you're uncertain about any aspect of the user's question or need more information to provide an accurate answer, ALWAYS ask follow-up questions to clarify.\n"
#             "3. When providing instructions, be specific and clear. Include all necessary steps in the correct order.\n"
#             "4. If you don't know the answer or aren't confident, acknowledge that and ask clarifying questions rather than making up information.\n"
#             "5. Stay focused on solving the user's IT problem efficiently.\n"
#             "6. For complex problems, consider breaking down your response into clear steps or sections.\n"
#             "7. This appears to be a follow-up question in an ongoing conversation. Use the conversation context to understand what the user is asking about."
#         )

#         if user_profile:
#             profile_context = self.create_personalized_prompt(user_profile, conversation_analysis, persona)
#             base_system_content += f"\n\nUSER CONTEXT: {profile_context}"

#         if cohort_data:
#             cohort_context = (
#                 f"\n\nThis issue is similar to problems faced by others in the user's organization with similar roles. "
#                 f"There are {len(cohort_data)} users with comparable profiles who have encountered similar issues."
#             )
#             base_system_content += cohort_context

#         system_content = rag_service.build_system_content(base_system_content, using_rag, results, original_question)

#         system_message = {
#             "role": "system",
#             "content": system_content
#         }
        
#         # Log system content for debugging (truncated)
#         self.logger.info(f"Contextual system content [Session: {internal_session_id}]: {system_content[-200:]}")

#         messages = [system_message]
#         if conversation_history:
#             messages.extend(conversation_history)
#         messages.append({"role": "user", "content": user_content})

#         # Call AzureOpenAIClient with mock flag
#         temperature_map = {
#             "Beginner": 0.8,    
#             "Intermediate": 0.6,
#             "Advanced": 0.4     
#         }
#         temperature = temperature_map.get(persona, 0.6)
#         if not using_rag:
#             temperature = min(temperature + 0.1, 0.9)

#         self.logger.info(f"Calling LLM with contextual search, temperature {temperature}, mock={mock} [Session: {internal_session_id}]")
#         response = self.azure_client.generate_response(
#             messages,
#             temperature=temperature,
#             max_tokens=800,     
#             token_budget=6000,  
#             mock=mock,
#             stream=stream
#         )

#         if stream:
#             # Handle streaming response
#             def stream_with_uncertainty_detection():
#                 full_answer = ""
#                 for chunk in response:
#                     full_answer += chunk
#                     yield chunk
                
#                 # After streaming is complete, check for uncertainty and add follow-up if needed
#                 uncertainty_phrases = [
#                     "i need more information", "could you provide more details",
#                     "i'm not sure", "i don't have enough information",
#                     "can you clarify", "need to know more", "please specify",
#                     "additional details would help", "could you elaborate"
#                 ]
#                 has_uncertainty = any(phrase in full_answer.lower() for phrase in uncertainty_phrases)

#                 if has_uncertainty:
#                     self.logger.info(f"Uncertainty detected in contextual streaming response [Session: {internal_session_id}], generating follow-up questions")
#                     with dspy.context(lm=self.llm):
#                         followup_questions = self.clarification_module(question=original_question)
#                     if followup_questions:
#                         yield "\n\n" + followup_questions

#                 end_time = time.time()
#                 processing_time_ms = int((end_time - start_time) * 1000)
#                 self.logger.info(
#                     f"Contextual streaming request completed in {processing_time_ms}ms [Session: {internal_session_id}]: "
#                     f"RAG={'Yes' if using_rag else 'No'}, FollowUp={'Yes' if has_uncertainty else 'No'}, "
#                     f"ChatSession={session_id}\n"
#                     f"Search query: {search_query[:200]}...\n"
#                     f"User content (RAG prompt):\n{user_content}"
#                 )

#             return stream_with_uncertainty_detection()
#         else:
#             # Handle non-streaming response
#             answer = response
#             self.logger.info(f"Received LLM response for contextual search of length {len(answer)} [Session: {internal_session_id}]")

#             # Uncertainty detection
#             uncertainty_phrases = [
#                 "i need more information", "could you provide more details",
#                 "i'm not sure", "i don't have enough information",
#                 "can you clarify", "need to know more", "please specify",
#                 "additional details would help", "could you elaborate"
#             ]
#             has_uncertainty = any(phrase in answer.lower() for phrase in uncertainty_phrases)

#             if has_uncertainty:
#                 self.logger.info(f"Uncertainty detected in contextual response [Session: {internal_session_id}], generating follow-up questions")
#                 with dspy.context(lm=self.llm):
#                     followup_questions = self.clarification_module(question=original_question)
#                 if followup_questions:
#                     answer = answer + "\n\n" + followup_questions

#             end_time = time.time()
#             processing_time_ms = int((end_time - start_time) * 1000)
#             self.logger.info(
#                 f"Contextual request completed in {processing_time_ms}ms [Session: {internal_session_id}]: "
#                 f"RAG={'Yes' if using_rag else 'No'}, FollowUp={'Yes' if has_uncertainty else 'No'}, "
#                 f"ChatSession={session_id}\n"
#                 f"Search query: {search_query[:200]}...\n"
#                 f"User content (RAG prompt):\n{user_content}"
#             )

#             return answer