"""
Context builder service for handling persona, learning style, and wizard context.
"""
import time
from typing import Optional
from ..interfaces.base import ConversationContext
from services.rag_logger import get_rag_logger, create_chatbot_operation_id
from typing import Optional
from ..interfaces.base import ConversationContext


class ContextBuilderService:
    """Service for building contextual instructions and prompts."""
    
    def __init__(self):
        self.rag_logger = get_rag_logger()
    
    def build_persona_instructions(self, persona: Optional[str]) -> str:
        """Get persona-specific instructions with logging."""
        start_time = time.time()
        operation_id = create_chatbot_operation_id("context_builder")
        
        try:
            persona_map = {
                "beginner": (
                    "BEGINNER USER - Tailor your response for someone new to technology:\n"
                    "• Use simple, non-technical language and explain any technical terms you must use\n"
                    "• Provide detailed step-by-step instructions with clear action words (click, type, select)\n"
                    "• Use analogies and comparisons to familiar concepts when explaining technical concepts\n"
                    "• Start with the simplest solution first, even if it's not the most comprehensive\n"
                    "• Be encouraging and reassuring - avoid making them feel overwhelmed\n"
                    "• Include warnings about what NOT to do to prevent mistakes\n"
                    "• Offer to walk through steps slowly and ask if they need clarification"
                ),
                "intermediate": (
                    "INTERMEDIATE USER - Tailor your response for someone with moderate technical knowledge:\n"
                    "• Use standard IT terminology but briefly explain complex concepts\n"
                    "• Provide efficient solutions with clear reasoning behind recommendations\n"
                    "• Include both quick fixes and more thorough approaches\n"
                    "• Assume they can navigate basic software interfaces and follow multi-step processes\n"
                    "• Provide context about why certain solutions work better than others\n"
                    "• Include relevant troubleshooting tips and alternative approaches\n"
                    "• Reference standard IT practices and tools they should be familiar with"
                ),
                "advanced": (
                    "ADVANCED USER - Tailor your response for someone with strong technical knowledge:\n"
                    "• Use technical terminology freely and provide comprehensive solutions\n"
                    "• Focus on efficient, sophisticated approaches and root cause analysis\n"
                    "• Include multiple solution paths, edge cases, and optimization opportunities\n"
                    "• Assume familiarity with command line, system administration, and advanced troubleshooting\n"
                    "• Provide technical details, configuration options, and system implications\n"
                    "• Reference enterprise tools, group policies, and security considerations\n"
                    "• Include preventive measures and monitoring recommendations"
                )
            }
            
            # Normalize persona to lowercase for matching
            normalized_persona = persona.lower() if persona else "intermediate"
            selected_persona = normalized_persona if normalized_persona in persona_map else "intermediate"
            result = persona_map[selected_persona]
            
            processing_time = (time.time() - start_time) * 1000
            
            # Log persona processing metrics
            self.rag_logger.log_user_interaction_pattern(
                session_id="context_builder",
                user_id="system",
                interaction_type="persona_selection",
                interaction_data={
                    "operation_id": operation_id,
                    "original_persona": persona,
                    "normalized_persona": normalized_persona,
                    "selected_persona": selected_persona,
                    "processing_time_ms": processing_time,
                    "instruction_length": len(result),
                    "was_fallback": selected_persona != normalized_persona
                }
            )
            
            return result
            
        except Exception as e:
            processing_time = (time.time() - start_time) * 1000
            
            # Log error
            self.rag_logger.log_ai_service_error(
                "persona_instruction_building",
                str(e),
                {
                    "persona": persona,
                    "processing_time_ms": processing_time
                },
                "context_builder",
                "system",
                operation_id
            )
            
            # Return fallback
            return persona_map["intermediate"]
    
    def build_learning_style_instructions(self, learning_style: Optional[str]) -> str:
        """Get learning style-specific instructions with logging."""
        start_time = time.time()
        operation_id = create_chatbot_operation_id("context_builder")
        
        try:
            if not learning_style:
                return ""
                
            # Extract key learning style indicators
            learning_style_lower = learning_style.lower()
            
            adjustments = []
            matched_keywords = []
            
            # Visual learners
            visual_keywords = ['visual', 'diagram', 'screenshot', 'graphic']
            if any(keyword in learning_style_lower for keyword in visual_keywords):
                matched_keywords.extend([kw for kw in visual_keywords if kw in learning_style_lower])
                adjustments.append(
                    "VISUAL LEARNING PREFERENCE: "
                    "• Use descriptive language about UI elements (colors, buttons, icons, positions)\n"
                    "• Reference visual landmarks and navigation paths\n"
                    "• Describe what they should see at each step\n"
                    "• Offer to provide screenshots or diagrams when helpful\n"
                    "• Use spatial descriptions (top-left, bottom-right, etc.)"
                )
            
            # Reading/writing learners
            reading_keywords = ['reading', 'writing', 'text', 'documentation', 'guide', 'instruction']
            if any(keyword in learning_style_lower for keyword in reading_keywords):
                matched_keywords.extend([kw for kw in reading_keywords if kw in learning_style_lower])
                adjustments.append(
                    "READING/WRITING LEARNING PREFERENCE: "
                    "• Provide detailed written explanations with proper terminology\n"
                    "• Include references to official documentation when relevant\n"
                    "• Use structured, well-organized information with clear headings\n"
                    "• Provide comprehensive step-by-step written instructions\n"
                    "• Include relevant links to additional reading materials"
                )
            
            # Hands-on/kinesthetic learners
            hands_on_keywords = ['hands-on', 'practical', 'doing', 'interactive', 'try', 'practice']
            if any(keyword in learning_style_lower for keyword in hands_on_keywords):
                matched_keywords.extend([kw for kw in hands_on_keywords if kw in learning_style_lower])
                adjustments.append(
                    "HANDS-ON LEARNING PREFERENCE: "
                    "• Emphasize practical actions and concrete steps to try immediately\n"
                    "• Encourage active problem-solving and experimentation\n"
                    "• Provide practice exercises or test scenarios when appropriate\n"
                    "• Frame solutions in terms of 'do this, then try that'\n"
                    "• Suggest safe ways to practice and explore the solution"
                )
            
            # Auditory learners (in case mentioned)
            auditory_keywords = ['auditory', 'listening', 'hearing', 'verbal', 'discussion']
            if any(keyword in learning_style_lower for keyword in auditory_keywords):
                matched_keywords.extend([kw for kw in auditory_keywords if kw in learning_style_lower])
                adjustments.append(
                    "AUDITORY LEARNING PREFERENCE: "
                    "• Use conversational, explanatory language\n"
                    "• Provide verbal walkthroughs and talk through the reasoning\n"
                    "• Suggest discussing the solution with colleagues when appropriate\n"
                    "• Use descriptive explanations of processes and procedures"
                )
            
            result = "\n\n".join(adjustments)
            processing_time = (time.time() - start_time) * 1000
            
            # Log learning style processing metrics
            self.rag_logger.log_user_interaction_pattern(
                session_id="context_builder",
                user_id="system",
                interaction_type="learning_style_processing",
                interaction_data={
                    "operation_id": operation_id,
                    "original_learning_style": learning_style,
                    "matched_keywords": matched_keywords,
                    "adjustments_count": len(adjustments),
                    "processing_time_ms": processing_time,
                    "instruction_length": len(result),
                    "has_visual": any('visual' in kw for kw in matched_keywords),
                    "has_reading": any(kw in ['reading', 'writing', 'text'] for kw in matched_keywords),
                    "has_hands_on": any(kw in ['hands-on', 'practical'] for kw in matched_keywords),
                    "has_auditory": any(kw in ['auditory', 'listening'] for kw in matched_keywords)
                }
            )
            
            return result
            
        except Exception as e:
            processing_time = (time.time() - start_time) * 1000
            
            # Log error
            self.rag_logger.log_ai_service_error(
                "learning_style_instruction_building",
                str(e),
                {
                    "learning_style": learning_style,
                    "processing_time_ms": processing_time
                },
                "context_builder",
                "system",
                operation_id
            )
            
            return ""
    
    def build_wizard_context(self, context: ConversationContext) -> str:
        """Build wizard context string from conversation context with logging."""
        start_time = time.time()
        operation_id = create_chatbot_operation_id(context.session_id or "context_builder")
        
        try:
            wizard_context_parts = []
            wizard_fields = {}
            
            if context.wizard_help_needed:
                wizard_context_parts.append(f"Help Needed: {context.wizard_help_needed}")
                wizard_fields['help_needed'] = context.wizard_help_needed
            if context.wizard_stage:
                wizard_context_parts.append(f"Stage: {context.wizard_stage}")
                wizard_fields['stage'] = context.wizard_stage
            if context.wizard_issue_type:
                wizard_context_parts.append(f"Issue Type: {context.wizard_issue_type}")
                wizard_fields['issue_type'] = context.wizard_issue_type
            if context.wizard_issue_context:
                wizard_context_parts.append(f"Issue Context: {context.wizard_issue_context}")
                wizard_fields['issue_context'] = context.wizard_issue_context
            if context.wizard_device:
                wizard_context_parts.append(f"Device: {context.wizard_device}")
                wizard_fields['device'] = context.wizard_device
            if context.wizard_software:
                wizard_context_parts.append(f"Software: {context.wizard_software}")
                wizard_fields['software'] = context.wizard_software
            
            result = ""
            if wizard_context_parts:
                wizard_context_str = "\n".join(wizard_context_parts)
                result = (
                    f"WIZARD CONTEXT: The user has provided the following context about their issue:\n"
                    f"{wizard_context_str}\n\n"
                    f"Use this specific context to provide highly targeted and relevant assistance. "
                    f"Focus your response on the specific device, software, and issue type mentioned."
                )
            elif context.wizard_system_prompt:
                result = f"WIZARD CONTEXT: {context.wizard_system_prompt}"
                wizard_fields['system_prompt'] = context.wizard_system_prompt
            
            processing_time = (time.time() - start_time) * 1000
            
            # Log wizard context building metrics
            self.rag_logger.log_user_interaction_pattern(
                session_id=context.session_id or "context_builder",
                user_id=context.user_id or "system",
                interaction_type="wizard_context_building",
                interaction_data={
                    "operation_id": operation_id,
                    "wizard_fields": wizard_fields,
                    "fields_count": len(wizard_fields),
                    "context_parts_count": len(wizard_context_parts),
                    "processing_time_ms": processing_time,
                    "result_length": len(result),
                    "has_help_needed": bool(context.wizard_help_needed),
                    "has_stage": bool(context.wizard_stage),
                    "has_issue_type": bool(context.wizard_issue_type),
                    "has_issue_context": bool(context.wizard_issue_context),
                    "has_device": bool(context.wizard_device),
                    "has_software": bool(context.wizard_software),
                    "has_system_prompt": bool(context.wizard_system_prompt)
                }
            )
            
            return result
            
        except Exception as e:
            processing_time = (time.time() - start_time) * 1000
            
            # Log error
            self.rag_logger.log_ai_service_error(
                "wizard_context_building",
                str(e),
                {
                    "session_id": context.session_id,
                    "user_id": context.user_id,
                    "processing_time_ms": processing_time
                },
                context.session_id or "context_builder",
                context.user_id or "system",
                operation_id
            )
            
            return ""
    
    def build_combined_instructions(self, context: ConversationContext) -> str:
        """Build combined persona and learning style instructions with logging."""
        start_time = time.time()
        operation_id = create_chatbot_operation_id(context.session_id or "context_builder")
        
        try:
            persona_start = time.time()
            persona_instr = self.build_persona_instructions(context.persona)
            persona_time = (time.time() - persona_start) * 1000
            
            learning_style_start = time.time()
            learning_style_instr = self.build_learning_style_instructions(context.learning_style)
            learning_style_time = (time.time() - learning_style_start) * 1000
            
            if learning_style_instr:
                result = f"{persona_instr}\n\n{learning_style_instr}"
            else:
                result = persona_instr
            
            processing_time = (time.time() - start_time) * 1000
            
            # Log combined instruction building metrics
            self.rag_logger.log_user_interaction_pattern(
                session_id=context.session_id or "context_builder",
                user_id=context.user_id or "system",
                interaction_type="combined_instructions_building",
                interaction_data={
                    "operation_id": operation_id,
                    "persona": context.persona,
                    "learning_style": context.learning_style,
                    "persona_processing_time_ms": persona_time,
                    "learning_style_processing_time_ms": learning_style_time,
                    "total_processing_time_ms": processing_time,
                    "result_length": len(result),
                    "has_learning_style_adjustments": bool(learning_style_instr),
                    "persona_instruction_length": len(persona_instr),
                    "learning_style_instruction_length": len(learning_style_instr)
                }
            )
            
            return result
            
        except Exception as e:
            processing_time = (time.time() - start_time) * 1000
            
            # Log error
            self.rag_logger.log_ai_service_error(
                "combined_instructions_building",
                str(e),
                {
                    "persona": context.persona,
                    "learning_style": context.learning_style,
                    "processing_time_ms": processing_time
                },
                context.session_id or "context_builder",
                context.user_id or "system",
                operation_id
            )
            
            # Return fallback
            return self.build_persona_instructions(context.persona)

