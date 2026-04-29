class RAGService:
    def __init__(self):
        # Initialize semantic analyzer for intelligent query analysis
        self._semantic_analyzer = None
        self._relevance_assessor = None
        # Initialize RAG logger for structured logging
        from .rag_logger import get_rag_logger
        self._rag_logger = get_rag_logger()
    
    def _get_semantic_analyzer(self):
        """Lazy initialization of semantic analyzer to avoid circular imports."""
        if self._semantic_analyzer is None:
            try:
                from .dspy_components.modules import SemanticQueryAnalyzer
                import dspy
                if hasattr(dspy.settings, 'lm') and dspy.settings.lm is not None:
                    self._semantic_analyzer = SemanticQueryAnalyzer()
                else:
                    self._semantic_analyzer = None
            except Exception as e:
                import logging
                logging.getLogger("rag_service").warning(f"Could not initialize semantic analyzer: {e}")
                self._semantic_analyzer = None
        return self._semantic_analyzer
    
    def _get_relevance_assessor(self):
        """Lazy initialization of relevance assessor to avoid circular imports."""
        if self._relevance_assessor is None:
            try:
                from .dspy_components.modules import DocumentRelevanceAssessor
                import dspy
                if hasattr(dspy.settings, 'lm') and dspy.settings.lm is not None:
                    self._relevance_assessor = DocumentRelevanceAssessor()
                else:
                    self._relevance_assessor = None
            except Exception as e:
                import logging
                logging.getLogger("rag_service").warning(f"Could not initialize relevance assessor: {e}")
                self._relevance_assessor = None
        return self._relevance_assessor
    
    @staticmethod
    def build_rag_prompt(results: dict, question: str, session_id: str = None, user_id: str = None) -> str:
        """
        Build RAG prompt from combined search results (documentation + uploaded files)
        """
        context = []
        selected_documents = []  # Track documents used in context building
        
        # Handle combined results from both indexes
        combined_docs = results.get("combined_value", [])
        if not combined_docs:
            # Fallback to old format for backward compatibility
            combined_docs = results.get("value", [])
        
        for i, doc in enumerate(combined_docs, start=1):
            source_type = doc.get("source_type", "documentation")
            
            # Debug logging to see what fields are available
            import logging
            logger = logging.getLogger("rag_service")
            logger.info(f"Document {i} fields: {list(doc.keys())}")
            
            merged_content = doc.get('merged_content')
            merged_content_length = len(merged_content) if merged_content is not None else 0
            
            logger.info(f"Document {i} sample: fileName={doc.get('fileName', 'N/A')}, "
                       f"has_captions={bool(doc.get('@search.captions'))}, "
                       f"merged_content_length={merged_content_length}, "
                       f"merged_content_is_none={merged_content is None}")
            
            # Debug the actual captions content
            captions = doc.get('@search.captions')
            if captions:
                logger.info(f"Document {i} captions details: {captions}")
            else:
                logger.info(f"Document {i} has no captions")
                
            if source_type == "uploaded_file":
                # Handle uploaded file content
                file_name = doc.get("FileName", doc.get("file_name", f"File {i}"))
                content = doc.get("Content", doc.get("content", ""))
                user_question = doc.get("user_question", "")  # This field might not exist in new schema
                
                # Use captions if available, otherwise use content
                caption = ""
                if doc.get("@search.captions"):
                    caption = doc.get("@search.captions", [{"text": ""}])[0]["text"]
                    logger.info(f"Document {i} using captions: '{caption[:200]}...'")
                else:
                    # Truncate content if it's very long
                    caption = content[:1500] + "..." if len(content) > 1500 else content
                    logger.info(f"Document {i} using content: '{content[:200]}...'")
                
                context_entry = f"{i}. [UPLOADED FILE] {file_name}"
                if user_question:
                    context_entry += f" (User's question about this file: {user_question})"
                context_entry += f": {caption}"
                context.append(context_entry)
                
                # Track document for logging
                selected_documents.append({
                    'name': file_name,
                    'type': 'uploaded_file',
                    'score': doc.get('@search.score', 0),
                    'content_length': len(caption),
                    'content_source': 'captions' if doc.get("@search.captions") else 'content'
                })
                
            else:
                # Handle documentation content (original format)
                name = doc.get("fileName", f"Doc {i}")
                
                # Try multiple content sources to find the actual procedures
                merged_content = doc.get("merged_content") or ""
                chunk_text = doc.get("chunkText") or ""
                captions = doc.get("@search.captions")
                
                # Log what we have available
                logger.info(f"Document {i} content sources: merged_content={len(merged_content)}, chunkText={len(chunk_text)}, captions={bool(captions)}")
                
                if chunk_text and len(chunk_text) > 100:
                    # Try chunkText first - it might contain the actual procedures
                    caption = chunk_text[:2500] + "..." if len(chunk_text) > 2500 else chunk_text
                    logger.info(f"Document {i} using chunkText (length={len(chunk_text)}): '{caption[:200]}...'")
                elif merged_content and len(merged_content) > 100:
                    # Use merged_content if chunkText is insufficient
                    caption = merged_content[:5000] + "..." if len(merged_content) > 5000 else merged_content
                    logger.info(f"Document {i} using merged_content (length={len(merged_content)}): '{caption[:200]}...'")
                elif captions:
                    # Fallback to captions only if other sources are insufficient
                    caption = captions[0]["text"]
                    logger.info(f"Document {i} using captions: '{caption[:200]}...'")
                else:
                    caption = "No content available"
                    logger.info(f"Document {i} has no content available")
                    
                context.append(f"{i}. [DOCUMENTATION] {name}: {caption}")
                
                # Track document for logging
                content_source = 'chunkText' if chunk_text and len(chunk_text) > 100 else (
                    'merged_content' if merged_content and len(merged_content) > 100 else 'captions'
                )
                selected_documents.append({
                    'name': name,
                    'type': 'documentation',
                    'score': doc.get('@search.score', 0),
                    'content_length': len(caption),
                    'content_source': content_source
                })
        
        if not context:
            return question
        
        final_prompt = (
            "Relevant information:\n" +
            "\n".join(context) +
            f"\n\nUser's question: {question}"
        )
        
        # Log comprehensive context building
        if session_id and user_id and selected_documents:
            from .rag_logger import get_rag_logger
            import time
            
            rag_logger = get_rag_logger()
            operation_id = f"rag_{session_id}_{int(time.time() * 1000)}"
            
            rag_logger.log_rag_context_building(
                session_id, user_id, operation_id,
                selected_documents, len(final_prompt)
            )
        
        return final_prompt

    @staticmethod
    def build_rag_prompt_legacy(results: dict, question: str) -> str:
        """
        Legacy method for backward compatibility with old search format
        """
        context = []
        for i, doc in enumerate(results.get("value", []), start=1):
            name = doc.get("fileName", f"Doc {i}")
            caption = doc.get("@search.captions", [{"text": ""}])[0]["text"]
            context.append(f"{i}. {name}: {caption}")
        return (
            "Relevant documentation:\n" +
            "\n".join(context) +
            f"\n\nUser's question: {question}"
        )

    def is_query_too_generic(self, question: str, session_id: str = None, user_id: str = None) -> bool:
        """
        Determine if a query is too generic using semantic understanding when available,
        with fallback to simple heuristics.
        """
        import logging
        logger = logging.getLogger("rag_service")
        
        # Try semantic analysis first
        semantic_analyzer = self._get_semantic_analyzer()
        if semantic_analyzer:
            try:
                is_generic, reasoning = semantic_analyzer.is_query_generic(question)
                logger.info(f"Semantic analysis: '{question}' -> Generic: {is_generic} (Reasoning: {reasoning})")
                
                # Log semantic analysis with structured logging
                if session_id and user_id:
                    self._rag_logger.log_semantic_analysis(
                        "generic_query_detection", question, is_generic, 
                        None, session_id, user_id
                    )
                
                return is_generic
            except Exception as e:
                logger.warning(f"Semantic analysis failed, falling back to heuristics: {e}")
        
        # Fallback to simple heuristics
        is_generic = self._fallback_generic_detection(question)
        
        # Log fallback analysis
        if session_id and user_id:
            self._rag_logger.log_semantic_analysis(
                "generic_query_detection_fallback", question, is_generic, 
                None, session_id, user_id
            )
        
        return is_generic
    
    def detect_mentioned_products(self, question: str, session_id: str = None, user_id: str = None) -> list:
        """
        Detect products/systems mentioned in question using semantic understanding when available,
        with fallback to keyword matching.
        """
        import logging
        logger = logging.getLogger("rag_service")
        
        # Try semantic analysis first
        semantic_analyzer = self._get_semantic_analyzer()
        if semantic_analyzer:
            try:
                products, confidence = semantic_analyzer.detect_mentioned_products(question)
                logger.info(f"Semantic product detection: '{question}' -> Products: {products} (Confidence: {confidence})")
                
                # Log semantic analysis with structured logging
                if session_id and user_id:
                    self._rag_logger.log_semantic_analysis(
                        "product_detection", question, products, 
                        confidence, session_id, user_id
                    )
                
                return products
            except Exception as e:
                logger.warning(f"Semantic product detection failed, falling back to keyword matching: {e}")
        
        # Fallback to keyword matching
        products = self._fallback_product_detection(question)
        
        # Log fallback analysis
        if session_id and user_id:
            self._rag_logger.log_semantic_analysis(
                "product_detection_fallback", question, products, 
                None, session_id, user_id
            )
        
        return products
    
    @staticmethod
    def check_document_relevance(docs: list, question: str, min_score: float = 0.75) -> tuple[bool, list]:
        """
        Check if documents are relevant enough to use for RAG.
        Returns (is_relevant, filtered_docs)
        """
        import logging
        logger = logging.getLogger("rag_service")
        
        if not docs:
            return False, []
        
        # Check search scores if available
        high_relevance_docs = []
        medium_relevance_docs = []
        
        for doc in docs:
            search_score = doc.get("@search.score", 0)
            source_type = doc.get("source_type", "documentation")
            
            logger.info(f"Document relevance check: {doc.get('fileName', 'Unknown')} "
                       f"(score: {search_score}, type: {source_type})")
            
            # Uploaded files are always considered relevant since user specifically uploaded them
            if source_type == "uploaded_file":
                high_relevance_docs.append(doc)
            elif search_score >= min_score:
                high_relevance_docs.append(doc)
            elif search_score >= 0.6:  # Medium relevance threshold
                medium_relevance_docs.append(doc)
        
        # If we have high relevance docs, use them
        if high_relevance_docs:
            logger.info(f"Found {len(high_relevance_docs)} high relevance documents")
            return True, high_relevance_docs
        
        # If we only have medium relevance docs, be more careful
        if medium_relevance_docs:
            logger.info(f"Found {len(medium_relevance_docs)} medium relevance documents")
            # Check if the question is generic - if so, don't use medium relevance docs
            rag_service = RAGService()
            if rag_service.is_query_too_generic(question):
                logger.info("Query is too generic, not using medium relevance documents")
                return False, []
            else:
                logger.info("Query is specific enough, using medium relevance documents")
                return True, medium_relevance_docs
        
        logger.info("No relevant documents found above threshold")
        return False, []

    def validate_document_query_match(self, docs: list, question: str, previous_docs: list = None, is_followup: bool = False, session_id: str = None, user_id: str = None) -> list:
        """
        Validate that retrieved documents match the user's query context using fine-grained semantic assessment.
        Returns a list of documents that are highly relevant.
        
        Args:
            docs: Documents to validate
            question: Current user question
            previous_docs: List of previously referenced document names
            is_followup: Whether this is a follow-up question
        """
        import logging
        logger = logging.getLogger("rag_service")
        
        if not docs:
            return []
        
        # For follow-up questions with previous documents, skip relevance assessment entirely
        if is_followup and previous_docs:
            logger.info(f"Follow-up question detected with {len(previous_docs)} previous docs - skipping relevance assessment")
            highly_relevant_docs = []
            
            for doc in docs:
                doc_title = doc.get("fileName", doc.get("file_name", ""))
                is_previous_doc = self._is_document_match(doc_title, previous_docs)
                
                if is_previous_doc:
                    logger.info(f"Retaining previous document for follow-up: '{doc_title}'")
                    highly_relevant_docs.append(doc)
                else:
                    logger.info(f"New document in follow-up context: '{doc_title}' - will assess normally")
            
            # If we found previous documents, return them without further assessment
            if highly_relevant_docs:
                logger.info(f"Returning {len(highly_relevant_docs)} previous documents for follow-up question")
                return highly_relevant_docs
            
            # If no previous documents found, fall through to normal assessment
            logger.info("No previous documents found in follow-up context, proceeding with normal assessment")
            
        # Use semantic relevance assessor for fine-grained checking
        relevance_assessor = self._get_relevance_assessor()
        if not relevance_assessor:
            logger.warning("Relevance assessor not available, using basic validation.")
            # Fallback to avoid filtering if the component is missing
            return docs

        highly_relevant_docs = []
        documents_analyzed = []  # For new comprehensive logging
        
        for doc in docs:
            doc_title = doc.get("fileName", doc.get("file_name", ""))
            
            # Get a content snippet for assessment
            doc_snippet = ""
            if doc.get("@search.captions"):
                doc_snippet = doc.get("@search.captions", [{"text": ""}])[0]["text"]
            elif doc.get("merged_content"):
                doc_snippet = doc.get("merged_content", "")[:500] # Use first 500 chars
            
            if not doc_snippet:
                logger.warning(f"Skipping relevance check for doc '{doc_title}' due to no content.")
                highly_relevant_docs.append(doc) # Keep it if we can't check it
                continue

            try:
                is_relevant, reasoning = relevance_assessor.forward(
                    question=question,
                    doc_title=doc_title,
                    doc_snippet=doc_snippet
                )
                
                logger.info(f"Relevance check for '{doc_title}': Relevant={is_relevant}, Reason='{reasoning}'")
                
                # Log document relevance assessment with old system
                if session_id and user_id:
                    self._rag_logger.log_document_relevance(
                        doc_title, doc.get("@search.score", 0), 
                        is_relevant, reasoning, session_id, user_id
                    )
                
                # Store document analysis for new comprehensive logging
                doc_analysis = {
                    'name': doc_title,
                    'initial_score': doc.get("@search.score", 0.0),
                    'type': doc.get('source_type', 'unknown'),
                    'fine_grained_relevant': is_relevant,
                    'reasoning': reasoning
                }
                documents_analyzed.append(doc_analysis)
                
                if is_relevant:
                    highly_relevant_docs.append(doc)
                    
            except Exception as e:
                logger.error(f"Error during relevance assessment for doc '{doc_title}': {e}")
                # Keep the document if the check fails to avoid incorrectly discarding it
                highly_relevant_docs.append(doc)
        
        # Log comprehensive analysis with new system
        if session_id and user_id and documents_analyzed:
            operation_id = f"rag_{session_id}_{int(time.time() * 1000)}"
            self._rag_logger.log_rag_analysis(
                session_id, user_id, operation_id, 
                documents_analyzed
            )
        
        return highly_relevant_docs
    
    def _is_document_match(self, doc_title: str, previous_docs: list) -> bool:
        """
        Check if a document title matches any of the previous documents.
        Uses flexible matching similar to the boost logic.
        """
        doc_title_clean = doc_title.lower().replace('.pdf', '').replace('_safe', '').replace('-', ' ')
        
        for prev_doc in previous_docs:
            prev_doc_clean = prev_doc.lower().replace('.pdf', '').replace('_safe', '').replace('-', ' ')
            
            if (prev_doc_clean in doc_title_clean or 
                doc_title_clean in prev_doc_clean or 
                any(word in doc_title_clean for word in prev_doc_clean.split() if len(word) > 3)):
                return True
        
        return False

    def _extract_products_from_docs(self, docs: list) -> list:
        """Extract products mentioned in document names/content."""
        products = set()
        for doc in docs:
            doc_name = doc.get("fileName", doc.get("FileName", doc.get("file_name", ""))).lower()
            doc_content = ""
            
            if doc.get("@search.captions"):
                doc_content = doc.get("@search.captions", [{"text": ""}])[0]["text"].lower()
            elif doc.get("Content"):
                doc_content = doc.get("Content", "").lower()
            elif doc.get("merged_content"):
                doc_content = doc.get("merged_content", "").lower()
            
            # Use semantic detection on document content
            doc_products = self.detect_mentioned_products(doc_name + " " + doc_content)
            products.update(doc_products)
        
        return list(products)
    
    def process_search_results(self, results: dict, question: str = None, previous_docs: list = None, is_followup: bool = False, session_id: str = None, user_id: str = None) -> tuple[bool, list]:
        """
        Process semantic search results and determine if RAG should be used.
        Now uses semantic understanding when available and includes comprehensive logging.
        
        Args:
            results: Search results
            question: User question
            previous_docs: Previously referenced documents
            is_followup: Whether this is a follow-up question
            session_id: Session ID for logging
            user_id: User ID for logging
        """
        import logging
        import time
        from .rag_logger import RAGSearchMetrics, RAGProcessingMetrics
        
        logger = logging.getLogger("rag_service")
        
        # Check for combined results first
        combined_docs = results.get("combined_value", [])
        if combined_docs:
            docs = combined_docs
        else:
            # Fallback to original format
            docs = results.get("value", [])
        
        # Extract search metrics from results
        general_results = results.get("general", {}).get("value", [])
        chatmedia_results = results.get("chatmedia", {}).get("value", [])
        
        # Calculate top scores
        top_scores = []
        for doc in docs[:5]:  # Top 5 scores
            score = doc.get("@search.score", 0)
            if score > 0:
                top_scores.append(score)
        
        # Create and log search metrics
        search_metrics = RAGSearchMetrics(
            query_original=question or "",
            total_documents_found=len(docs),
            general_index_results=len(general_results),
            chatmedia_index_results=len(chatmedia_results),
            combined_results=len(combined_docs),
            top_scores=top_scores
        )
        
        # Log with both old and new systems during transition
        if session_id and user_id:
            self._rag_logger.log_search_operation(search_metrics, session_id, user_id)
            
            # New comprehensive logging
            operation_id = f"rag_{session_id}_{int(time.time() * 1000)}"
            
            # Prepare search results for new logging
            search_results = []
            for doc in docs:
                search_results.append({
                    'title': doc.get('fileName', doc.get('file_name', 'Unknown')),
                    'score': doc.get('@search.score', 0.0),
                    'type': doc.get('source_type', 'unknown'),
                    'source': doc.get('source', 'unknown')
                })
            
            self._rag_logger.log_rag_search(
                session_id, user_id, operation_id, 
                question or "", search_results, 
                {'search_latency_ms': search_metrics.search_latency_ms}
            )
        
        if not docs:
            logger.info("No documents found in search results")
            
            # Log RAG decision - not using RAG
            if session_id and user_id:
                self._rag_logger.log_rag_decision(
                    question or "", False, 
                    "No documents found in search results", 
                    0, session_id, user_id
                )
            
            return False, []
        
        logger.info(f"Processing {len(docs)} documents for RAG decision")
        
        # Check document relevance
        is_relevant, filtered_docs = RAGService.check_document_relevance(docs, question or "")
        
        if not is_relevant:
            logger.info("Documents not relevant enough for RAG")
            
            # Log RAG decision - not using RAG due to low relevance
            if session_id and user_id:
                search_summary = {
                    'total_docs': len(docs),
                    'relevant_docs': 0,
                    'has_uploaded_files': any(doc.get('source_type') == 'uploaded_file' for doc in docs),
                    'is_followup': is_followup,
                    'previous_docs_count': len(previous_docs) if previous_docs else 0,
                    'top_scores': [doc.get('@search.score', 0) for doc in docs[:3]],
                    'document_types': list(set(doc.get('source_type', 'unknown') for doc in docs))
                }
                
                decision_reasoning = f"Not using RAG - documents not relevant enough. Found {len(docs)} documents but none passed relevance threshold."
                if is_followup:
                    decision_reasoning += " Follow-up question context considered."
                
                operation_id = f"rag_{session_id}_{int(time.time() * 1000)}"
                self._rag_logger.log_rag_decision(
                    session_id, user_id, operation_id,
                    False, decision_reasoning, search_summary
                )
            
            return False, []
        
        # Validate document-query match if we have the question
        final_docs = filtered_docs
        if question:
            logger.info(f"Performing fine-grained relevance check on {len(filtered_docs)} documents...")
            final_docs = self.validate_document_query_match(filtered_docs, question, previous_docs, is_followup)
            if not final_docs:
                logger.info("No highly relevant documents found after fine-grained check. Not using RAG.")
                
                # Log RAG decision - not using RAG due to fine-grained filtering
                if session_id and user_id:
                    search_summary = {
                        'total_docs': len(docs),
                        'relevant_docs': 0,
                        'has_uploaded_files': any(doc.get('source_type') == 'uploaded_file' for doc in filtered_docs),
                        'is_followup': is_followup,
                        'previous_docs_count': len(previous_docs) if previous_docs else 0,
                        'top_scores': [doc.get('@search.score', 0) for doc in filtered_docs[:3]],
                        'document_types': list(set(doc.get('source_type', 'unknown') for doc in filtered_docs))
                    }
                    
                    decision_reasoning = f"Not using RAG - no highly relevant documents after fine-grained assessment. Started with {len(filtered_docs)} documents but semantic relevance check filtered them out."
                    if is_followup:
                        decision_reasoning += " Follow-up question context considered."
                    
                    operation_id = f"rag_{session_id}_{int(time.time() * 1000)}"
                    self._rag_logger.log_rag_decision(
                        session_id, user_id, operation_id,
                        False, decision_reasoning, search_summary
                    )
                
                return False, []
        
        logger.info(f"Using RAG with {len(final_docs)} highly relevant documents")
        
        # Log final RAG decision with comprehensive summary
        if session_id and user_id:
            search_summary = {
                'total_docs': len(docs),
                'relevant_docs': len(final_docs),
                'has_uploaded_files': any(doc.get('source_type') == 'uploaded_file' for doc in final_docs),
                'is_followup': is_followup,
                'previous_docs_count': len(previous_docs) if previous_docs else 0,
                'top_scores': [doc.get('@search.score', 0) for doc in final_docs[:3]],
                'document_types': list(set(doc.get('source_type', 'unknown') for doc in final_docs))
            }
            
            decision_reasoning = f"Using RAG with {len(final_docs)} highly relevant documents after fine-grained assessment. "
            if is_followup and previous_docs:
                decision_reasoning += f"Follow-up question with {len(previous_docs)} previous documents. "
            if search_summary['has_uploaded_files']:
                decision_reasoning += "Includes user-uploaded files. "
            decision_reasoning += f"Document types: {', '.join(search_summary['document_types'])}"
            
            # Log comprehensive RAG decision
            operation_id = f"rag_{session_id}_{int(time.time() * 1000)}"
            self._rag_logger.log_rag_decision(
                session_id, user_id, operation_id,
                True, decision_reasoning, search_summary
            )
        
        return True, final_docs

    @staticmethod
    def has_uploaded_files(results: dict) -> bool:
        """
        Check if the search results contain any uploaded files
        """
        combined_docs = results.get("combined_value", [])
        return any(doc.get("source_type") == "uploaded_file" for doc in combined_docs)

    @staticmethod
    def get_file_analysis_instruction(results: dict) -> str:
        """
        Get specific instructions for file analysis if uploaded files are present
        """
        if not RAGService.has_uploaded_files(results):
            return ""
        
        return (
            "\n\nFILE ANALYSIS INSTRUCTIONS: "
            "The user has uploaded files that are relevant to their question. "
            "When referencing information from uploaded files, clearly indicate "
            "that the information comes from their uploaded file(s). "
            "If the user's question was specifically about analyzing uploaded content, "
            "focus primarily on that content while also providing general IT guidance as needed."
        )

    @staticmethod
    def get_rag_system_instruction(using_rag: bool, has_files: bool = False, question: str = None) -> str:
        """
        Get the RAG-specific system instruction based on whether RAG is being used.
        Now includes more nuanced instructions for better document usage.
        """
        if not using_rag:
            return (
                "\n\nIMPORTANT: No specific documentation was found for this question. "
                "Since this appears to be an IT-related question, please use your built-in knowledge "
                "to provide the best possible IT support answer. Rely on general best practices "
                "and common solutions for this type of IT issue. "
                "If the user's question is very general (like 'how do I reset my password?'), "
                "ask follow-up questions to understand their specific context, such as: "
                "- What type of account or system are they trying to access? "
                "- What device or application are they using? "
                "- Have they encountered any specific error messages? "
                "This will help you provide more targeted and useful assistance."
            )
        
        base_instruction = (
            "\n\nINSTRUCTIONS FOR USING PROVIDED DOCUMENTATION: "
            "You have been provided with relevant documentation and information sources above. "
            "However, you should be thoughtful about how you use this information. "
            
            "IMPORTANT GUIDELINES: "
            "1. First, assess whether the provided documentation actually matches the user's question. "
            "2. If the documentation is too specific (e.g., instructions for a specific device) and the user's question is general, "
            "   consider asking follow-up questions to understand their specific context instead of assuming they want the specific instructions. "
            "3. If the documentation is a good match for the user's question, then extract and present the relevant information. "
            "4. When you do use the documentation, be specific about which source you're referencing. "
            "5. If the documentation contains step-by-step procedures that match the user's needs, present them clearly and completely. "
            "6. Include specific details, requirements, contacts, or resources mentioned in the documentation when they're relevant. "
            
            "RESPONSE STRATEGY: "
            "- If the user's question is very general and the documentation is very specific, ask clarifying questions first. "
            "- If the user's question contains specific context that matches the documentation, provide the detailed instructions. "
            "- If you're unsure whether the documentation matches the user's needs, ask for clarification. "
            "- Always distinguish between information from the sources and your general knowledge. "
        )
        
        if has_files:
            base_instruction += (
                "\n\nFILE ANALYSIS: "
                "Pay special attention to uploaded files as they contain specific details about the user's situation. "
                "Files uploaded by the user are always relevant to their question and should be analyzed and referenced appropriately. "
            )
        
        # Add query-specific guidance using semantic understanding when available
        if question:
            rag_service = RAGService()
            if rag_service.is_query_too_generic(question):
                base_instruction += (
                    "\n\nNOTE: The user's question appears to be quite general. "
                    "Even though documentation was found, consider asking follow-up questions to understand "
                    "their specific context before providing detailed instructions. This will ensure you give "
                    "the most relevant and helpful response."
                )
            
            # Check if this looks like a context-dependent follow-up question
            question_lower = question.lower()
            context_indicators = ["my", "its", "this", "that", "the", "it"]
            if any(indicator in question_lower for indicator in context_indicators) and len(question.split()) < 6:
                base_instruction += (
                    "\n\nCONTEXT-DEPENDENT QUESTION DETECTED: "
                    "This appears to be a follow-up question that depends on previous conversation context. "
                    "CRITICAL: The user's question should be understood in the context of their original problem. "
                    "If the documentation doesn't directly address their specific issue from the conversation history, "
                    "do NOT provide generic instructions. Instead, focus on their actual problem and provide relevant troubleshooting steps. "
                    "The documentation should only be used if it directly helps with their original issue."
                )
        
        return base_instruction

    @staticmethod
    def build_system_content(base_content: str, using_rag: bool, results: dict = None, question: str = None) -> str:
        """
        Build the final system content with RAG-specific instructions
        """
        has_files = False
        if results:
            has_files = RAGService.has_uploaded_files(results)
        
        rag_instruction = RAGService.get_rag_system_instruction(using_rag, has_files, question)
        file_instruction = RAGService.get_file_analysis_instruction(results) if results else ""
        
        return base_content + rag_instruction + file_instruction

    @staticmethod
    def add_immediate_file_to_results(results: dict, file_content: dict) -> dict:
        """
        Add immediate file content to search results for same-request analysis
        
        Args:
            results: Existing search results
            file_content: Dict containing file info and content
                         {"filename": str, "content": str, "user_question": str}
        """
        # Create a fake search result for the immediate file
        immediate_file_doc = {
            "FileName": file_content.get("filename", "uploaded_file"),
            "Content": file_content.get("content", ""),
            "SessionID": file_content.get("session_id", ""),
            "MediaID": file_content.get("media_id", "immediate"),
            "ChunkID": "immediate",
            "source_type": "uploaded_file",
            "@search.score": 100,  # Give it high relevance
            "@search.captions": [{"text": file_content.get("content", "")[:500]}]  # Truncate for caption
        }
        
        # Add to results
        if "combined_value" not in results:
            results["combined_value"] = []
        if "chatmedia" not in results:
            results["chatmedia"] = {"value": []}
        
        # Insert at the beginning (highest priority)
        results["combined_value"].insert(0, immediate_file_doc)
        results["chatmedia"]["value"].insert(0, immediate_file_doc)
        
        return results
    
    def _fallback_generic_detection(self, question: str) -> bool:
        """
        Fallback method for detecting generic queries using simple heuristics.
        Used when semantic analysis is not available.
        """
        if not question:
            return True
        
        question_lower = question.lower()
        
        # Common generic IT questions
        generic_patterns = [
            "how do i reset my password",
            "how do i change my password", 
            "how do i log in",
            "how do i access",
            "how do i connect",
            "how do i install",
            "how do i update",
            "how do i fix",
            "what is wrong",
            "why isn't it working",
            "how do i get help",
            "how do i contact support"
        ]
        
        # Check if question matches generic patterns
        for pattern in generic_patterns:
            if pattern in question_lower:
                return True
        
        # Check for very short questions (likely generic)
        if len(question.split()) <= 3:
            return True
        
        return False
    
    def _fallback_product_detection(self, question: str) -> list:
        """
        Fallback method for detecting products/systems using keyword matching.
        Used when semantic analysis is not available.
        """
        if not question:
            return []
        
        question_lower = question.lower()
        products = []
        
        # Common IT products and systems
        product_keywords = {
            "windows": ["windows", "win10", "win11", "microsoft windows"],
            "mac": ["mac", "macos", "apple", "macbook", "imac"],
            "linux": ["linux", "ubuntu", "centos", "redhat", "debian"],
            "office": ["office", "word", "excel", "powerpoint", "outlook", "microsoft office"],
            "adobe": ["adobe", "acrobat", "photoshop", "illustrator", "indesign"],
            "chrome": ["chrome", "google chrome", "browser"],
            "firefox": ["firefox", "mozilla"],
            "edge": ["edge", "microsoft edge"],
            "teams": ["teams", "microsoft teams"],
            "zoom": ["zoom", "zoom meeting"],
            "slack": ["slack"],
            "outlook": ["outlook", "microsoft outlook"],
            "onedrive": ["onedrive", "microsoft onedrive"],
            "sharepoint": ["sharepoint", "microsoft sharepoint"],
            "active directory": ["active directory", "ad", "domain"],
            "vpn": ["vpn", "virtual private network"],
            "citrix": ["citrix"],
            "vmware": ["vmware", "vsphere", "horizon"],
            "blackberry": ["blackberry", "bb"],
            "iphone": ["iphone", "ios", "apple phone"],
            "android": ["android", "samsung", "google pixel"],
            "ipad": ["ipad", "apple tablet"],
            "tablet": ["tablet", "ipad", "android tablet"],
            "laptop": ["laptop", "notebook", "computer"],
            "desktop": ["desktop", "pc", "computer"],
            "printer": ["printer", "printing", "hp printer", "canon printer"],
            "scanner": ["scanner", "scanning"],
            "network": ["network", "wifi", "ethernet", "internet"],
            "email": ["email", "mail", "gmail", "outlook email"]
        }
        
        # Check for product mentions
        for product, keywords in product_keywords.items():
            for keyword in keywords:
                if keyword in question_lower:
                    products.append(product)
                    break  # Only add each product once
        
        return list(set(products))  # Remove duplicates