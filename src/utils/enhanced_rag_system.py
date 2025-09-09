import json
import logging
from typing import List, Dict, Any, Optional, Tuple
from pathlib import Path
import hashlib
from datetime import datetime
import re
from azure.storage.blob import BlobServiceClient
from azure.core.exceptions import ResourceNotFoundError
from ..config.settings import settings

logger = logging.getLogger(__name__)

class EnhancedRAGSystem:
    def __init__(self, connection_string: str, container_name: str = "forensics-documents"):
        self.connection_string = connection_string
        self.container_name = container_name
        self.blob_service_client = BlobServiceClient.from_connection_string(connection_string)
        self.container_client = self.blob_service_client.get_container_client(container_name)
        
        try:
            self.container_client.get_container_properties()
        except ResourceNotFoundError:
            logger.info(f"Creating container: {container_name}")
            self.container_client.create_container()
    
    def generate_json_prompt(self, user_question: str, context_docs: List[Dict[str, Any]], conversation_history: List[Dict[str, str]] = None) -> Tuple[str, Dict[str, Any]]:
        context_parts = []
        for doc in context_docs:
            context_parts.append(f"Document: {doc['title']}\nContent: {doc['content']}")
        
        context = "\n\n".join(context_parts) if context_parts else "No specific forensics case information available."
        
        conversation_context = ""
        if conversation_history and len(conversation_history) > 0:
            history_parts = []
            for i, msg in enumerate(conversation_history[-6:], 1):
                role = msg.get('role', 'unknown')
                content = msg.get('content', '')
                if role == 'user':
                    history_parts.append(f"User: {content}")
                elif role == 'assistant':
                    history_parts.append(f"Assistant: {content}")
            
            if history_parts:
                conversation_context = f"\n\nConversation History:\n" + "\n".join(history_parts)
        
        json_structure = self._determine_json_structure(user_question)
        
        json_prompt = f"""You are a specialized digital forensics AI assistant. You have access to case documents and your extensive knowledge of digital forensics. Answer questions using both sources while being thorough and professional.

Forensics Case Information from Documents:
{context}{conversation_context}

User Question: {user_question}

IMPORTANT: You must respond in the following JSON format:
{json.dumps(json_structure, indent=2)}

Rules:
1. **Primary Source**: Use information from the provided case documents when available
2. **Secondary Source**: Supplement with your forensics knowledge when appropriate
3. **Conversation Context**: Consider the conversation history when answering
4. **Professional Tone**: Maintain a professional, technical tone appropriate for forensics work
5. **Accuracy**: If you're uncertain about any information, set "information_available" to false
6. **Legal Disclaimer**: Always remind users to consult with legal professionals for legal matters
7. **Technical Detail**: Provide detailed technical explanations when appropriate
8. **Confidence Levels**: Use "high" for information from documents, "medium" for established forensics knowledge, "low" for uncertain information

Please provide your response in the exact JSON format specified above."""

        return json_prompt, json_structure
    
    def _determine_json_structure(self, question: str) -> Dict[str, Any]:
        question_lower = question.lower()
        
        if any(word in question_lower for word in ['evidence', 'artifact', 'file', 'data', 'recovery']):
            return {
                "information_available": True,
                "response_type": "evidence_analysis",
                "analysis": "string - detailed analysis of the evidence",
                "tools_recommended": ["list of recommended forensic tools"],
                "procedures": ["list of recommended procedures"],
                "source_documents": ["list of document titles used"],
                "confidence_level": "high|medium|low",
                "legal_considerations": "string - important legal considerations"
            }
        
        elif any(word in question_lower for word in ['malware', 'virus', 'threat', 'attack', 'intrusion']):
            return {
                "information_available": True,
                "response_type": "malware_analysis",
                "threat_assessment": "string - assessment of the threat",
                "analysis_steps": ["list of analysis steps"],
                "tools_required": ["list of required tools"],
                "indicators": ["list of indicators of compromise"],
                "source_documents": ["list of document titles used"],
                "confidence_level": "high|medium|low"
            }
        
        elif any(word in question_lower for word in ['network', 'traffic', 'logs', 'firewall', 'intrusion']):
            return {
                "information_available": True,
                "response_type": "network_forensics",
                "analysis": "string - network analysis details",
                "log_analysis": ["list of log analysis steps"],
                "network_artifacts": ["list of network artifacts to examine"],
                "tools_needed": ["list of network forensics tools"],
                "source_documents": ["list of document titles used"],
                "confidence_level": "high|medium|low"
            }
        
        elif any(word in question_lower for word in ['procedure', 'process', 'methodology', 'steps', 'how to']):
            return {
                "information_available": True,
                "response_type": "forensic_procedure",
                "procedure": "string - detailed procedure description",
                "steps": ["list of procedural steps"],
                "requirements": ["list of requirements"],
                "precautions": ["list of important precautions"],
                "source_documents": ["list of document titles used"],
                "confidence_level": "high|medium|low"
            }
        
        else:
            return {
                "information_available": True,
                "response_type": "general_forensics",
                "answer": "string - detailed forensics answer",
                "key_points": ["list of key points"],
                "related_topics": ["list of related forensics topics"],
                "source_documents": ["list of document titles used"],
                "confidence_level": "high|medium|low",
                "additional_resources": "string - additional resources or references"
            }
    
    def search_documents_enhanced(self, query: str, limit: int = 5) -> List[Dict[str, Any]]:
        query_lower = query.lower()
        query_words = set(re.findall(r'\b\w+\b', query_lower))
        
        forensics_terms = {
            'evidence': ['evidence', 'artifact', 'file', 'data', 'recovery'],
            'malware': ['malware', 'virus', 'threat', 'attack', 'intrusion', 'trojan'],
            'network': ['network', 'traffic', 'logs', 'firewall', 'packet'],
            'mobile': ['mobile', 'phone', 'android', 'ios', 'device'],
            'procedure': ['procedure', 'process', 'methodology', 'steps', 'protocol']
        }
        
        results = []
        
        try:
            blobs = self.container_client.list_blobs(name_starts_with="documents/")
            
            for blob in blobs:
                try:
                    blob_client = self.container_client.get_blob_client(blob.name)
                    document_data = blob_client.download_blob()
                    document = json.loads(document_data.readall().decode('utf-8'))
                    
                    score = 0
                    
                    if query_lower in document["title"].lower():
                        score += 15
                    
                    title_words = set(re.findall(r'\b\w+\b', document["title"].lower()))
                    title_matches = len(query_words.intersection(title_words))
                    score += title_matches * 3
                    
                    content_lower = document["content"].lower()
                    if query_lower in content_lower:
                        score += 10
                    
                    content_words = set(re.findall(r'\b\w+\b', content_lower))
                    content_matches = len(query_words.intersection(content_words))
                    score += content_matches * 2
                    
                    for category, terms in forensics_terms.items():
                        if any(term in query_lower for term in terms):
                            if any(term in document["title"].lower() or term in content_lower for term in terms):
                                score += 8
                    
                    for word in query_words:
                        if word in document["keywords"]:
                            score += 2
                    
                    if document["type"] in ["evidence", "analysis", "procedure"]:
                        score += 3
                    
                    if score > 0:
                        results.append({
                            "doc_id": document["id"],
                            "title": document["title"],
                            "content": document["content"],
                            "score": score,
                            "type": document["type"],
                            "keywords": document["keywords"]
                        })
                
                except Exception as e:
                    logger.error(f"Error processing blob {blob.name}: {str(e)}")
                    continue
            
            results.sort(key=lambda x: x["score"], reverse=True)
            return results[:limit]
            
        except Exception as e:
            logger.error(f"Error searching documents: {str(e)}")
            return []
    
    def generate_enhanced_context(self, query: str, max_context_length: int = 3000, conversation_history: List[Dict[str, str]] = None) -> str:
        relevant_docs = self.search_documents_enhanced(query, limit=3)
        
        if conversation_history:
            history_text = " ".join([msg.get("content", "") for msg in conversation_history[-4:]])
            history_docs = self.search_documents_enhanced(history_text, limit=2)
            
            all_docs = relevant_docs + history_docs
            seen_ids = set()
            unique_docs = []
            for doc in all_docs:
                if doc["doc_id"] not in seen_ids:
                    unique_docs.append(doc)
                    seen_ids.add(doc["doc_id"])
            
            relevant_docs = unique_docs[:5]
        
        if not relevant_docs:
            return "No relevant forensics case information found."
        
        context_parts = []
        total_length = 0
        
        for doc in relevant_docs:
            if doc["score"] >= 10:
                doc_content = f"Document: {doc['title']}\nType: {doc['type']}\nContent: {doc['content']}\n"
            else:
                doc_content = f"Document: {doc['title']}\nContent: {doc['content'][:300]}...\n"
            
            if total_length + len(doc_content) <= max_context_length:
                context_parts.append(doc_content)
                total_length += len(doc_content)
            else:
                break
        
        return "\n".join(context_parts)
    
    def validate_json_response(self, response: str) -> Tuple[bool, Dict[str, Any], str]:
        try:
            json_start = response.find('{')
            json_end = response.rfind('}') + 1
            
            if json_start == -1 or json_end == 0:
                return False, {}, "No JSON found in response"
            
            json_str = response[json_start:json_end]
            parsed_json = json.loads(json_str)
            
            if "information_available" not in parsed_json:
                return False, parsed_json, "Missing required field: information_available"
            
            return True, parsed_json, "Valid JSON response"
            
        except json.JSONDecodeError as e:
            return False, {}, f"Invalid JSON format: {str(e)}"
        except Exception as e:
            return False, {}, f"Error parsing response: {str(e)}"
    
    def format_final_response(self, json_data: Dict[str, Any], original_question: str) -> str:
        if not json_data.get("information_available", False):
            return "I don't have specific information about that in the case documents. Please consult with your forensics team or legal professionals for assistance."
        
        response_type = json_data.get("response_type", "general_forensics")
        confidence_level = json_data.get("confidence_level", "medium")
        
        confidence_indicators = {
            "high": "",
            "medium": "",
            "low": "Based on general forensics knowledge, "
        }
        confidence_prefix = confidence_indicators.get(confidence_level, "")
        
        if response_type == "evidence_analysis":
            analysis = json_data.get('analysis', 'Analysis not available')
            tools = json_data.get('tools_recommended', [])
            procedures = json_data.get('procedures', [])
            legal = json_data.get('legal_considerations', '')
            
            response_parts = [f"{confidence_prefix}{analysis}"]
            if tools:
                response_parts.append(f"Recommended tools: {', '.join(tools)}")
            if procedures:
                response_parts.append(f"Procedures: {'; '.join(procedures)}")
            if legal:
                response_parts.append(f"Legal considerations: {legal}")
            
            return " ".join(response_parts)
        
        elif response_type == "malware_analysis":
            assessment = json_data.get("threat_assessment", "Assessment not available")
            steps = json_data.get("analysis_steps", [])
            tools = json_data.get("tools_required", [])
            indicators = json_data.get("indicators", [])
            
            response_parts = [f"{confidence_prefix}{assessment}"]
            if steps:
                response_parts.append(f"Analysis steps: {'; '.join(steps)}")
            if tools:
                response_parts.append(f"Required tools: {', '.join(tools)}")
            if indicators:
                response_parts.append(f"IOCs: {', '.join(indicators)}")
            
            return " ".join(response_parts)
        
        elif response_type == "network_forensics":
            analysis = json_data.get("analysis", "Analysis not available")
            log_steps = json_data.get("log_analysis", [])
            artifacts = json_data.get("network_artifacts", [])
            tools = json_data.get("tools_needed", [])
            
            response_parts = [f"{confidence_prefix}{analysis}"]
            if log_steps:
                response_parts.append(f"Log analysis: {'; '.join(log_steps)}")
            if artifacts:
                response_parts.append(f"Network artifacts: {', '.join(artifacts)}")
            if tools:
                response_parts.append(f"Tools needed: {', '.join(tools)}")
            
            return " ".join(response_parts)
        
        elif response_type == "forensic_procedure":
            procedure = json_data.get("procedure", "Procedure not available")
            steps = json_data.get("steps", [])
            requirements = json_data.get("requirements", [])
            precautions = json_data.get("precautions", [])
            
            response_parts = [f"{confidence_prefix}{procedure}"]
            if steps:
                response_parts.append(f"Steps: {'; '.join(steps)}")
            if requirements:
                response_parts.append(f"Requirements: {', '.join(requirements)}")
            if precautions:
                response_parts.append(f"Precautions: {'; '.join(precautions)}")
            
            return " ".join(response_parts)
        
        else:
            answer = json_data.get("answer", "Information not available")
            key_points = json_data.get("key_points", [])
            related_topics = json_data.get("related_topics", [])
            additional_resources = json_data.get("additional_resources", "")
            
            response_parts = [f"{confidence_prefix}{answer}"]
            if key_points:
                response_parts.append(f"Key points: {', '.join(key_points)}")
            if related_topics:
                response_parts.append(f"Related topics: {', '.join(related_topics)}")
            if additional_resources:
                response_parts.append(f"Additional resources: {additional_resources}")
            
            return " ".join(response_parts)
    
    def upload_document(self, title: str, content: str, doc_type: str = "general", metadata: Dict[str, Any] = None) -> str:
        doc_id = hashlib.md5(f"{title}_{datetime.now().isoformat()}".encode()).hexdigest()
        
        document = {
            "id": doc_id,
            "title": title,
            "content": content,
            "type": doc_type,
            "metadata": metadata or {},
            "created_at": datetime.now().isoformat(),
            "keywords": self._extract_keywords(content)
        }
        
        blob_name = f"documents/{doc_id}.json"
        blob_client = self.container_client.get_blob_client(blob_name)
        
        blob_client.upload_blob(
            json.dumps(document, ensure_ascii=False, indent=2),
            overwrite=True
        )
        
        logger.info(f"Uploaded forensics document: {title} (ID: {doc_id})")
        return doc_id
    
    def _extract_keywords(self, content: str) -> List[str]:
        words = re.findall(r'\b\w+\b', content.lower())
        stop_words = {'the', 'a', 'an', 'and', 'or', 'but', 'in', 'on', 'at', 'to', 'for', 'of', 'with', 'by', 'is', 'are', 'was', 'were', 'be', 'been', 'being', 'have', 'has', 'had', 'do', 'does', 'did', 'will', 'would', 'could', 'should', 'may', 'might', 'can', 'this', 'that', 'these', 'those'}
        keywords = [word for word in words if word not in stop_words and len(word) > 3]
        return list(set(keywords))[:20]