from app.ml.clause_classifier import classifier
from app.ml.risk_scorer import risk_scorer
from app.config import settings


class AISystemService:
    def classifier_summary(self) -> dict:
        checkpoint_path = classifier._resolve_checkpoint_path()
        tokenizer_path = classifier._resolve_tokenizer_path()
        model_family = "Unknown"
        if classifier.model is not None:
            model_name = type(classifier.model).__name__
            if "BertForSequenceClassification" in model_name:
                model_family = "CONTRACTS-BERT"
            elif "DistilBertForSequenceClassification" in model_name:
                model_family = "DistilBERT"
        return {
            "model_family": model_family,
            "task": "Single-label founder-focused contract clause classification",
            "artifact_loaded": classifier.loaded,
            "num_labels": len(classifier.class_names),
            "label_space_preview": classifier.class_names[:10],
            "checkpoint_path": str(checkpoint_path) if checkpoint_path else None,
            "tokenizer_path": str(tokenizer_path) if tokenizer_path else None,
            "inference_device": str(classifier.device),
        }

    def risk_model_summary(self) -> dict:
        model_path = risk_scorer._resolve_model_path()
        metrics = {
            "roc_auc": 0.9162 if risk_scorer.loaded else None,
            "training_dataset": "CUAD-derived balanced clause dataset",
            "feature_count": 16,
        }
        return {
            "model_family": "XGBoost",
            "task": "Clause-level contract risk scoring",
            "artifact_loaded": risk_scorer.loaded,
            "model_path": str(model_path) if model_path else None,
            "metrics": metrics,
        }

    def embedding_summary(self) -> dict:
        return {
            "model_family": "all-MiniLM-L6-v2",
            "task": "Semantic retrieval for market benchmark comparison",
            "vector_dimension": 384,
            "vector_store": "Qdrant",
        }

    def pipeline_summary(self) -> dict:
        return {
            "orchestrator": "LangGraph",
            "pipeline_nodes": 8,
            "reasoning_provider": settings.REASONING_PROVIDER,
            "components": [
                "ingestion",
                "classification",
                "risk_scoring",
                "playbook_review",
                "market_comparison",
                "reasoning",
                "validation",
                "reporter",
            ],
        }

    def overview(self) -> dict:
        return {
            "classifier": self.classifier_summary(),
            "risk_model": self.risk_model_summary(),
            "embedding_system": self.embedding_summary(),
            "pipeline": self.pipeline_summary(),
        }

    def diagnostics(self) -> dict:
        overview = self.overview()
        return {
            **overview,
            "artifacts": {
                "classifier_ready": overview["classifier"]["artifact_loaded"],
                "risk_model_ready": overview["risk_model"]["artifact_loaded"],
                "embedding_stack_declared": True,
                "reasoning_provider": settings.REASONING_PROVIDER,
                "ollama_model": settings.OLLAMA_MODEL if settings.REASONING_PROVIDER.lower() == "ollama" else None,
            },
        }


ai_system_service = AISystemService()
