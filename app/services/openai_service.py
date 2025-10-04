from typing import Dict, List, Any, Optional
import asyncio
import json
import logging
from datetime import datetime
from app.core.config import settings
from openai import AsyncOpenAI
import numpy as np

logger = logging.getLogger(__name__)


class OpenAIService:
    """Service OpenAI avec superposition de modèles GPT-4"""
    
    def __init__(self):
        if not settings.OPENAI_API_KEY:
            raise ValueError("OPENAI_API_KEY non configurée")
        
        self.client = AsyncOpenAI(api_key=settings.OPENAI_API_KEY)
        
        # Configuration des modèles par tâche
        self.models = {
            "transaction_categorization": settings.OPENAI_MODEL_TRANSACTION,
            "investment_analysis": settings.OPENAI_MODEL_INVESTMENT,
            "anomaly_detection": settings.OPENAI_MODEL_ANOMALY,
            "chat": settings.OPENAI_MODEL_CHAT
        }

    async def categorize_transaction_ensemble(
        self, 
        description: str, 
        amount: float, 
        merchant: str = None,
        historical_context: List[Dict] = None
    ) -> Dict[str, Any]:
        """Superposition de modèles GPT-4 pour catégoriser une transaction"""
        
        # Préparer le contexte
        context = self._build_transaction_context(description, amount, merchant, historical_context)
        
        # Prompts spécialisés pour différents aspects
        prompts = {
            "primary": self._build_categorization_prompt(description, amount, merchant),
            "contextual": self._build_contextual_prompt(context, historical_context),
            "validation": self._build_validation_prompt(description, amount)
        }
        
        # Exécuter les analyses en parallèle
        tasks = []
        for model_type, prompt in prompts.items():
            task = self._analyze_with_model(
                model=self.models["transaction_categorization"],
                prompt=prompt,
                task_type="categorization",
                model_variant=model_type
            )
            tasks.append(task)
        
        results = await asyncio.gather(*tasks, return_exceptions=True)
        
        # Agrégation intelligente des résultats
        final_result = self._aggregate_categorization_results(results)
        
        return final_result

    async def analyze_investment_ensemble(
        self,
        investment_data: Dict[str, Any],
        market_data: Dict[str, Any] = None,
        user_profile: Dict[str, Any] = None
    ) -> Dict[str, Any]:
        """Analyse d'investissement avec superposition GPT-4"""
        
        # Prompts spécialisés
        prompts = {
            "risk_analysis": self._build_risk_analysis_prompt(investment_data, market_data),
            "portfolio_optimization": self._build_portfolio_prompt(investment_data, user_profile),
            "market_analysis": self._build_market_analysis_prompt(market_data),
            "feasibility": self._build_feasibility_prompt(investment_data, user_profile)
        }
        
        # Exécution en parallèle
        tasks = []
        for analysis_type, prompt in prompts.items():
            task = self._analyze_with_model(
                model=self.models["investment_analysis"],
                prompt=prompt,
                task_type="investment_analysis",
                model_variant=analysis_type
            )
            tasks.append(task)
        
        results = await asyncio.gather(*tasks, return_exceptions=True)
        
        # Synthèse des analyses
        final_analysis = self._synthesize_investment_analysis(results, investment_data)
        
        return final_analysis

    async def detect_anomalies_ensemble(
        self,
        transaction: Dict[str, Any],
        user_patterns: Dict[str, Any],
        family_patterns: Dict[str, Any] = None
    ) -> Dict[str, Any]:
        """Détection d'anomalies avec superposition GPT-4"""
        
        prompts = {
            "behavioral": self._build_behavioral_anomaly_prompt(transaction, user_patterns),
            "statistical": self._build_statistical_anomaly_prompt(transaction, user_patterns),
            "contextual": self._build_contextual_anomaly_prompt(transaction, family_patterns),
            "temporal": self._build_temporal_anomaly_prompt(transaction, user_patterns)
        }
        
        tasks = []
        for anomaly_type, prompt in prompts.items():
            task = self._analyze_with_model(
                model=self.models["anomaly_detection"],
                prompt=prompt,
                task_type="anomaly_detection",
                model_variant=anomaly_type
            )
            tasks.append(task)
        
        results = await asyncio.gather(*tasks, return_exceptions=True)
        
        # Score composite d'anomalie
        anomaly_score = self._compute_anomaly_score(results)
        
        return {
            "is_anomaly": anomaly_score > 0.7,
            "anomaly_score": anomaly_score,
            "confidence": max([r.get("confidence", 0) for r in results if isinstance(r, dict)]),
            "reasons": self._extract_anomaly_reasons(results),
            "timestamp": datetime.utcnow().isoformat()
        }

    async def financial_chat_ensemble(
        self,
        user_message: str,
        user_context: Dict[str, Any],
        conversation_history: List[Dict] = None
    ) -> Dict[str, Any]:
        """Copilot financier avec superposition GPT-4"""
        
        # Analyse du type de question
        question_analysis = await self._analyze_question_type(user_message)
        
        # Prompts spécialisés selon le type
        if question_analysis["type"] == "budget_advice":
            prompt = self._build_budget_advice_prompt(user_message, user_context)
            model = self.models["chat"]
        elif question_analysis["type"] == "investment_advice":
            prompt = self._build_investment_advice_prompt(user_message, user_context)
            model = self.models["investment_analysis"]
        elif question_analysis["type"] == "transaction_analysis":
            prompt = self._build_transaction_analysis_prompt(user_message, user_context)
            model = self.models["transaction_categorization"]
        else:
            prompt = self._build_general_financial_prompt(user_message, user_context)
            model = self.models["chat"]
        
        # Génération de la réponse
        response = await self._generate_response(model, prompt, conversation_history)
        
        return {
            "response": response["content"],
            "confidence": response["confidence"],
            "sources": response.get("sources", []),
            "follow_up_questions": response.get("follow_up_questions", []),
            "timestamp": datetime.utcnow().isoformat()
        }

    async def _analyze_with_model(
        self,
        model: str,
        prompt: str,
        task_type: str,
        model_variant: str
    ) -> Dict[str, Any]:
        """Analyser avec un modèle GPT-4 spécifique"""
        try:
            response = await self.client.chat.completions.create(
                model=model,
                messages=[
                    {"role": "system", "content": self._get_system_prompt(task_type)},
                    {"role": "user", "content": prompt}
                ],
                max_tokens=settings.OPENAI_MAX_TOKENS,
                temperature=settings.OPENAI_TEMPERATURE,
                response_format={"type": "json_object"}
            )
            
            result = json.loads(response.choices[0].message.content)
            result["model_variant"] = model_variant
            result["model"] = model
            result["timestamp"] = datetime.utcnow().isoformat()
            
            return result
            
        except Exception as e:
            logger.error(f"Erreur OpenAI {model_variant}: {e}")
            return {
                "error": str(e),
                "model_variant": model_variant,
                "confidence": 0.0
            }

    def _get_system_prompt(self, task_type: str) -> str:
        """Prompts système spécialisés"""
        prompts = {
            "categorization": """
            Tu es un expert en catégorisation de transactions financières.
            Analyse la transaction et retourne une catégorie appropriée.
            Format JSON: {"category": "nom", "subcategory": "nom", "confidence": 0.0-1.0, "reasoning": "explication"}
            """,
            
            "investment_analysis": """
            Tu es un conseiller financier expert en investissements.
            Analyse l'investissement proposé et fournis une recommandation détaillée.
            Format JSON: {"recommendation": "buy/sell/hold", "confidence": 0.0-1.0, "risk_level": "low/medium/high", "reasoning": "explication détaillée"}
            """,
            
            "anomaly_detection": """
            Tu es un expert en détection d'anomalies financières.
            Analyse si cette transaction est inhabituelle par rapport aux patterns utilisateur.
            Format JSON: {"is_anomaly": true/false, "confidence": 0.0-1.0, "reasons": ["raison1", "raison2"], "severity": "low/medium/high"}
            """,
            
            "chat": """
            Tu es un assistant financier personnel expert.
            Réponds aux questions financières de manière claire et précise.
            Format JSON: {"response": "réponse", "confidence": 0.0-1.0, "sources": ["source1"], "follow_up_questions": ["question1"]}
            """
        }
        
        return prompts.get(task_type, prompts["chat"])

    def _build_transaction_context(self, description: str, amount: float, merchant: str, historical: List[Dict]) -> str:
        """Construire le contexte pour l'analyse de transaction"""
        context = f"Transaction: {description}\nMontant: {amount} FCFA"
        
        if merchant:
            context += f"\nCommerçant: {merchant}"
        
        if historical:
            recent_categories = [t.get("category", "unknown") for t in historical[-10:]]
            context += f"\nCatégories récentes: {', '.join(recent_categories)}"
        
        return context

    def _build_categorization_prompt(self, description: str, amount: float, merchant: str) -> str:
        """Prompt pour catégorisation principale"""
        return f"""
        Analyse cette transaction financière :
        
        Description: {description}
        Montant: {amount} FCFA
        Commerçant: {merchant or 'Non spécifié'}
        
        Catégorise cette transaction selon les catégories standards :
        - Alimentation
        - Transport
        - Logement
        - Santé
        - Éducation
        - Divertissement
        - Vêtements
        - Services
        - Épargne/Investissement
        - Autres
        
        Retourne la catégorie la plus appropriée avec un sous-catégorie et ta confiance.
        """

    def _aggregate_categorization_results(self, results: List[Dict]) -> Dict[str, Any]:
        """Agréger les résultats de catégorisation"""
        valid_results = [r for r in results if isinstance(r, dict) and "error" not in r]
        
        if not valid_results:
            return {"category": "Autres", "confidence": 0.0, "reasoning": "Erreur d'analyse"}
        
        # Vote pondéré par confiance
        category_scores = {}
        for result in valid_results:
            category = result.get("category", "Autres")
            confidence = result.get("confidence", 0.0)
            category_scores[category] = category_scores.get(category, 0.0) + confidence
        
        # Sélectionner la catégorie avec le score le plus élevé
        best_category = max(category_scores, key=category_scores.get)
        best_score = category_scores[best_category]
        
        # Normaliser la confiance
        total_score = sum(category_scores.values())
        normalized_confidence = best_score / total_score if total_score > 0 else 0.0
        
        return {
            "category": best_category,
            "confidence": min(normalized_confidence, 1.0),
            "reasoning": f"Analyse basée sur {len(valid_results)} modèles",
            "all_scores": category_scores,
            "timestamp": datetime.utcnow().isoformat()
        }

    def _compute_anomaly_score(self, results: List[Dict]) -> float:
        """Calculer un score d'anomalie composite"""
        valid_results = [r for r in results if isinstance(r, dict) and "error" not in r]
        
        if not valid_results:
            return 0.0
        
        # Poids selon le type d'analyse
        weights = {
            "behavioral": 0.4,
            "statistical": 0.3,
            "contextual": 0.2,
            "temporal": 0.1
        }
        
        weighted_score = 0.0
        total_weight = 0.0
        
        for result in valid_results:
            variant = result.get("model_variant", "")
            weight = weights.get(variant, 0.1)
            
            if result.get("is_anomaly", False):
                confidence = result.get("confidence", 0.0)
                weighted_score += confidence * weight
                total_weight += weight
        
        return weighted_score / total_weight if total_weight > 0 else 0.0

    def _extract_anomaly_reasons(self, results: List[Dict]) -> List[str]:
        """Extraire les raisons d'anomalie"""
        reasons = []
        for result in results:
            if isinstance(result, dict) and "reasons" in result:
                reasons.extend(result["reasons"])
        return list(set(reasons))  # Supprimer les doublons

    # Méthodes helper pour les prompts (implémentation simplifiée)
    def _build_contextual_prompt(self, context: str, historical: List[Dict]) -> str:
        return f"Contexte: {context}\nAnalyse avec le contexte historique."
    
    def _build_validation_prompt(self, description: str, amount: float) -> str:
        return f"Valide la catégorisation pour: {description} ({amount} FCFA)"
    
    def _build_risk_analysis_prompt(self, investment_data: Dict, market_data: Dict) -> str:
        return f"Analyse de risque pour: {investment_data}"
    
    def _build_portfolio_prompt(self, investment_data: Dict, user_profile: Dict) -> str:
        return f"Optimisation portefeuille: {investment_data}"
    
    def _build_market_analysis_prompt(self, market_data: Dict) -> str:
        return f"Analyse de marché: {market_data}"
    
    def _build_feasibility_prompt(self, investment_data: Dict, user_profile: Dict) -> str:
        return f"Faisabilité: {investment_data} pour {user_profile}"
    
    def _build_behavioral_anomaly_prompt(self, transaction: Dict, patterns: Dict) -> str:
        return f"Analyse comportementale: {transaction}"
    
    def _build_statistical_anomaly_prompt(self, transaction: Dict, patterns: Dict) -> str:
        return f"Analyse statistique: {transaction}"
    
    def _build_contextual_anomaly_prompt(self, transaction: Dict, family_patterns: Dict) -> str:
        return f"Analyse contextuelle: {transaction}"
    
    def _build_temporal_anomaly_prompt(self, transaction: Dict, patterns: Dict) -> str:
        return f"Analyse temporelle: {transaction}"
    
    async def _analyze_question_type(self, message: str) -> Dict[str, Any]:
        """Analyser le type de question posée"""
        # Implémentation simplifiée - pourrait utiliser un autre appel GPT-4
        if any(word in message.lower() for word in ["budget", "épargne", "dépenses"]):
            return {"type": "budget_advice"}
        elif any(word in message.lower() for word in ["investir", "portefeuille", "action"]):
            return {"type": "investment_advice"}
        elif any(word in message.lower() for word in ["transaction", "catégorie"]):
            return {"type": "transaction_analysis"}
        else:
            return {"type": "general"}
    
    def _build_budget_advice_prompt(self, message: str, context: Dict) -> str:
        return f"Conseil budgétaire: {message}\nContexte: {context}"
    
    def _build_investment_advice_prompt(self, message: str, context: Dict) -> str:
        return f"Conseil investissement: {message}\nContexte: {context}"
    
    def _build_transaction_analysis_prompt(self, message: str, context: Dict) -> str:
        return f"Analyse transaction: {message}\nContexte: {context}"
    
    def _build_general_financial_prompt(self, message: str, context: Dict) -> str:
        return f"Question financière: {message}\nContexte: {context}"
    
    async def _generate_response(self, model: str, prompt: str, history: List[Dict]) -> Dict[str, Any]:
        """Générer une réponse avec historique"""
        messages = [
            {"role": "system", "content": self._get_system_prompt("chat")},
        ]
        
        # Ajouter l'historique
        for msg in history[-5:]:  # Limiter à 5 messages récents
            messages.append(msg)
        
        messages.append({"role": "user", "content": prompt})
        
        response = await self.client.chat.completions.create(
            model=model,
            messages=messages,
            max_tokens=settings.OPENAI_MAX_TOKENS,
            temperature=settings.OPENAI_TEMPERATURE,
            response_format={"type": "json_object"}
        )
        
        return json.loads(response.choices[0].message.content)
    
    def _synthesize_investment_analysis(self, results: List[Dict], investment_data: Dict) -> Dict[str, Any]:
        """Synthétiser l'analyse d'investissement"""
        valid_results = [r for r in results if isinstance(r, dict) and "error" not in r]
        
        if not valid_results:
            return {"recommendation": "hold", "confidence": 0.0, "reasoning": "Erreur d'analyse"}
        
        # Logique de synthèse simplifiée
        recommendations = [r.get("recommendation", "hold") for r in valid_results]
        confidences = [r.get("confidence", 0.0) for r in valid_results]
        
        # Vote majoritaire
        recommendation_counts = {}
        for rec in recommendations:
            recommendation_counts[rec] = recommendation_counts.get(rec, 0) + 1
        
        final_recommendation = max(recommendation_counts, key=recommendation_counts.get)
        avg_confidence = sum(confidences) / len(confidences)
        
        return {
            "recommendation": final_recommendation,
            "confidence": avg_confidence,
            "reasoning": f"Analyse basée sur {len(valid_results)} modèles",
            "detailed_analysis": valid_results,
            "timestamp": datetime.utcnow().isoformat()
        }
