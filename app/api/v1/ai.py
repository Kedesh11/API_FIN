from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session
from typing import Dict, Any, List, Optional
from app.core.database import get_db
from app.core.dependencies import get_current_user
from app.services.openai_service import OpenAIService
from app.models.user import User
from app.models.transaction import Transaction
from app.models.investment import Investment
from pydantic import BaseModel, Field
import logging

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/ai", tags=["ai"])


# Schémas Pydantic
class TransactionCategorizationRequest(BaseModel):
    """Requête pour catégorisation de transaction"""
    description: str = Field(..., min_length=1, max_length=500)
    amount: float = Field(..., gt=0)
    merchant: Optional[str] = Field(None, max_length=255)
    currency: str = Field(default="XOF")
    transaction_date: Optional[str] = None


class TransactionCategorizationResponse(BaseModel):
    """Réponse de catégorisation"""
    category: str
    subcategory: Optional[str] = None
    confidence: float
    reasoning: str
    all_scores: Dict[str, float]
    timestamp: str


class InvestmentAnalysisRequest(BaseModel):
    """Requête d'analyse d'investissement"""
    investment_id: Optional[str] = None
    amount: float = Field(..., gt=0)
    currency: str = Field(default="XOF")
    type: str  # ETF, stock, bond, crypto, etc.
    risk_tolerance: str  # conservative, moderate, aggressive
    time_horizon: int = Field(..., ge=1, le=600)  # mois
    current_portfolio: Optional[Dict[str, Any]] = None


class InvestmentAnalysisResponse(BaseModel):
    """Réponse d'analyse d'investissement"""
    recommendation: str  # buy, sell, hold
    confidence: float
    risk_level: str
    reasoning: str
    detailed_analysis: List[Dict[str, Any]]
    timestamp: str


class AnomalyDetectionRequest(BaseModel):
    """Requête de détection d'anomalie"""
    transaction_id: Optional[str] = None
    description: str
    amount: float
    merchant: Optional[str] = None
    transaction_date: str


class AnomalyDetectionResponse(BaseModel):
    """Réponse de détection d'anomalie"""
    is_anomaly: bool
    anomaly_score: float
    confidence: float
    reasons: List[str]
    severity: str
    timestamp: str


class ChatRequest(BaseModel):
    """Requête de chat financier"""
    message: str = Field(..., min_length=1, max_length=1000)
    context: Optional[Dict[str, Any]] = None
    conversation_history: Optional[List[Dict[str, str]]] = None


class ChatResponse(BaseModel):
    """Réponse de chat financier"""
    response: str
    confidence: float
    sources: List[str]
    follow_up_questions: List[str]
    timestamp: str


@router.post("/categorize-transaction", response_model=TransactionCategorizationResponse)
async def categorize_transaction(
    request: TransactionCategorizationRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """Catégoriser une transaction avec superposition GPT-4"""
    try:
        openai_service = OpenAIService()
        
        # Récupérer l'historique récent de l'utilisateur
        recent_transactions = db.query(Transaction).filter(
            Transaction.user_id == current_user.id,
            Transaction.status == "completed"
        ).order_by(Transaction.created_at.desc()).limit(20).all()
        
        historical_context = [
            {
                "description": t.description,
                "amount": float(t.amount),
                "category": t.category,
                "merchant": t.merchant
            }
            for t in recent_transactions
        ]
        
        # Analyse avec superposition
        result = await openai_service.categorize_transaction_ensemble(
            description=request.description,
            amount=request.amount,
            merchant=request.merchant,
            historical_context=historical_context
        )
        
        logger.info(f"Transaction catégorisée pour {current_user.email}: {result['category']}")
        
        return TransactionCategorizationResponse(
            category=result["category"],
            subcategory=result.get("subcategory"),
            confidence=result["confidence"],
            reasoning=result["reasoning"],
            all_scores=result.get("all_scores", {}),
            timestamp=result["timestamp"]
        )
        
    except Exception as e:
        logger.error(f"Erreur lors de la catégorisation: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Erreur lors de la catégorisation de la transaction"
        )


@router.post("/analyze-investment", response_model=InvestmentAnalysisResponse)
async def analyze_investment(
    request: InvestmentAnalysisRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """Analyser un investissement avec superposition GPT-4"""
    try:
        openai_service = OpenAIService()
        
        # Préparer les données d'investissement
        investment_data = {
            "amount": request.amount,
            "currency": request.currency,
            "type": request.type,
            "risk_tolerance": request.risk_tolerance,
            "time_horizon_months": request.time_horizon,
            "current_portfolio": request.current_portfolio
        }
        
        # Données de marché (simplifiées - à enrichir avec des APIs réelles)
        market_data = {
            "current_rates": {"XOF": 0.0015, "EUR": 0.02, "USD": 0.05},
            "market_volatility": "medium",
            "economic_indicators": {"inflation": 2.5, "gdp_growth": 3.2}
        }
        
        # Profil utilisateur
        user_profile = {
            "age": 35,  # À récupérer depuis le profil utilisateur
            "income": 500000,  # À récupérer depuis les données utilisateur
            "investment_experience": "intermediate",
            "financial_goals": ["retirement", "education"]
        }
        
        # Analyse avec superposition
        result = await openai_service.analyze_investment_ensemble(
            investment_data=investment_data,
            market_data=market_data,
            user_profile=user_profile
        )
        
        logger.info(f"Investissement analysé pour {current_user.email}: {result['recommendation']}")
        
        return InvestmentAnalysisResponse(
            recommendation=result["recommendation"],
            confidence=result["confidence"],
            risk_level=result.get("risk_level", "medium"),
            reasoning=result["reasoning"],
            detailed_analysis=result.get("detailed_analysis", []),
            timestamp=result["timestamp"]
        )
        
    except Exception as e:
        logger.error(f"Erreur lors de l'analyse d'investissement: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Erreur lors de l'analyse d'investissement"
        )


@router.post("/detect-anomaly", response_model=AnomalyDetectionResponse)
async def detect_anomaly(
    request: AnomalyDetectionRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """Détecter une anomalie avec superposition GPT-4"""
    try:
        openai_service = OpenAIService()
        
        # Récupérer les patterns de l'utilisateur
        user_transactions = db.query(Transaction).filter(
            Transaction.user_id == current_user.id,
            Transaction.status == "completed"
        ).order_by(Transaction.created_at.desc()).limit(100).all()
        
        # Analyser les patterns
        user_patterns = {
            "average_amount": sum(float(t.amount) for t in user_transactions) / len(user_transactions) if user_transactions else 0,
            "common_merchants": list(set(t.merchant for t in user_transactions if t.merchant)),
            "common_categories": list(set(t.category for t in user_transactions if t.category)),
            "spending_frequency": len(user_transactions) / 30 if user_transactions else 0,  # transactions par jour
            "amount_range": {
                "min": min(float(t.amount) for t in user_transactions) if user_transactions else 0,
                "max": max(float(t.amount) for t in user_transactions) if user_transactions else 0
            }
        }
        
        # Patterns familiaux si applicable
        family_patterns = None
        # TODO: Récupérer les patterns de la famille si l'utilisateur en fait partie
        
        # Transaction à analyser
        transaction_data = {
            "description": request.description,
            "amount": request.amount,
            "merchant": request.merchant,
            "date": request.transaction_date
        }
        
        # Détection avec superposition
        result = await openai_service.detect_anomalies_ensemble(
            transaction=transaction_data,
            user_patterns=user_patterns,
            family_patterns=family_patterns
        )
        
        # Déterminer la sévérité
        severity = "low"
        if result["anomaly_score"] > 0.8:
            severity = "high"
        elif result["anomaly_score"] > 0.6:
            severity = "medium"
        
        result["severity"] = severity
        
        logger.info(f"Anomalie détectée pour {current_user.email}: {result['is_anomaly']} (score: {result['anomaly_score']})")
        
        return AnomalyDetectionResponse(
            is_anomaly=result["is_anomaly"],
            anomaly_score=result["anomaly_score"],
            confidence=result["confidence"],
            reasons=result["reasons"],
            severity=severity,
            timestamp=result["timestamp"]
        )
        
    except Exception as e:
        logger.error(f"Erreur lors de la détection d'anomalie: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Erreur lors de la détection d'anomalie"
        )


@router.post("/chat", response_model=ChatResponse)
async def financial_chat(
    request: ChatRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """Copilot financier avec superposition GPT-4"""
    try:
        openai_service = OpenAIService()
        
        # Construire le contexte utilisateur
        user_context = {
            "user_id": str(current_user.id),
            "currency": current_user.currency,
            "language": current_user.language,
            "timezone": current_user.timezone,
            "financial_profile": {
                "total_transactions": db.query(Transaction).filter(Transaction.user_id == current_user.id).count(),
                "primary_categories": db.query(Transaction.category).filter(
                    Transaction.user_id == current_user.id,
                    Transaction.category.isnot(None)
                ).distinct().all(),
                "average_monthly_spending": 0,  # TODO: Calculer
                "savings_rate": 0  # TODO: Calculer
            }
        }
        
        # Analyse de la question et génération de réponse
        result = await openai_service.financial_chat_ensemble(
            user_message=request.message,
            user_context=user_context,
            conversation_history=request.conversation_history
        )
        
        logger.info(f"Chat financier pour {current_user.email}: {len(result['response'])} caractères")
        
        return ChatResponse(
            response=result["response"],
            confidence=result["confidence"],
            sources=result.get("sources", []),
            follow_up_questions=result.get("follow_up_questions", []),
            timestamp=result["timestamp"]
        )
        
    except Exception as e:
        logger.error(f"Erreur lors du chat financier: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Erreur lors du traitement de votre question"
        )


@router.get("/health")
async def ai_health_check():
    """Vérifier l'état du service AI"""
    try:
        openai_service = OpenAIService()
        
        # Test simple pour vérifier la connectivité
        test_result = await openai_service._analyze_with_model(
            model="gpt-4-turbo-preview",
            prompt="Test de connectivité",
            task_type="chat",
            model_variant="health_check"
        )
        
        return {
            "status": "healthy",
            "openai_connected": "error" not in test_result,
            "models_configured": len(openai_service.models),
            "timestamp": test_result.get("timestamp", "")
        }
        
    except Exception as e:
        logger.error(f"Erreur lors du health check AI: {e}")
        return {
            "status": "unhealthy",
            "error": str(e),
            "openai_connected": False
        }
