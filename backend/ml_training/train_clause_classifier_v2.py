import argparse
import json
from pathlib import Path

import numpy as np
import pandas as pd
import torch
from datasets import Dataset
from sklearn.metrics import accuracy_score, classification_report, f1_score
from sklearn.utils.class_weight import compute_class_weight
from transformers import (
    AutoModelForSequenceClassification,
    AutoTokenizer,
    Trainer,
    TrainingArguments,
)


class WeightedTrainer(Trainer):
    def __init__(self, class_weights=None, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.class_weights = class_weights

    def compute_loss(self, model, inputs, return_outputs=False, **kwargs):
        labels = inputs.pop("labels")
        outputs = model(**inputs)
        logits = outputs.get("logits")
        loss_fct = torch.nn.CrossEntropyLoss(
            weight=self.class_weights.to(logits.device) if self.class_weights is not None else None
        )
        loss = loss_fct(logits.view(-1, model.config.num_labels), labels.view(-1))
        return (loss, outputs) if return_outputs else loss


def tokenize_dataset(df: pd.DataFrame, tokenizer, max_length: int) -> Dataset:
    dataset = Dataset.from_pandas(df[["clause_text", "label_id"]], preserve_index=False)
    dataset = dataset.rename_column("label_id", "labels")

    def tokenize(batch):
        return tokenizer(
            batch["clause_text"],
            truncation=True,
            padding="max_length",
            max_length=max_length,
        )

    dataset = dataset.map(tokenize, batched=True)
    dataset.set_format(type="torch", columns=["input_ids", "attention_mask", "labels"])
    return dataset


def compute_metrics(eval_pred):
    logits, labels = eval_pred
    preds = np.argmax(logits, axis=-1)
    return {
        "accuracy": accuracy_score(labels, preds),
        "macro_f1": f1_score(labels, preds, average="macro"),
        "weighted_f1": f1_score(labels, preds, average="weighted"),
    }


def main():
    parser = argparse.ArgumentParser(description="Train clause classifier on founder contract dataset v2")
    parser.add_argument("--train-file", required=True)
    parser.add_argument("--valid-file", required=True)
    parser.add_argument("--test-file")
    parser.add_argument("--model-name", default="distilbert-base-uncased")
    parser.add_argument("--output-dir", default="artifacts/clause_classifier_v2")
    parser.add_argument("--epochs", type=int, default=8)
    parser.add_argument("--batch-size", type=int, default=16)
    parser.add_argument("--max-length", type=int, default=256)
    parser.add_argument("--learning-rate", type=float, default=2e-5)
    args = parser.parse_args()

    train_df = pd.read_csv(args.train_file)
    valid_df = pd.read_csv(args.valid_file)

    all_labels = sorted(set(train_df["clause_label"]).union(set(valid_df["clause_label"])))
    label_to_id = {label: idx for idx, label in enumerate(all_labels)}
    id_to_label = {idx: label for label, idx in label_to_id.items()}

    train_df["label_id"] = train_df["clause_label"].map(label_to_id)
    valid_df["label_id"] = valid_df["clause_label"].map(label_to_id)

    tokenizer = AutoTokenizer.from_pretrained(args.model_name)
    train_dataset = tokenize_dataset(train_df, tokenizer, args.max_length)
    valid_dataset = tokenize_dataset(valid_df, tokenizer, args.max_length)

    model = AutoModelForSequenceClassification.from_pretrained(
        args.model_name,
        num_labels=len(all_labels),
        id2label=id_to_label,
        label2id=label_to_id,
    )

    class_weights = compute_class_weight(
        class_weight="balanced",
        classes=np.array(list(range(len(all_labels)))),
        y=train_df["label_id"].to_numpy(),
    )
    class_weights = torch.tensor(class_weights, dtype=torch.float32)

    output_dir = Path(args.output_dir)
    output_dir.mkdir(parents=True, exist_ok=True)

    training_args = TrainingArguments(
        output_dir=str(output_dir / "checkpoints"),
        eval_strategy="epoch",
        save_strategy="epoch",
        logging_strategy="epoch",
        learning_rate=args.learning_rate,
        per_device_train_batch_size=args.batch_size,
        per_device_eval_batch_size=args.batch_size,
        num_train_epochs=args.epochs,
        weight_decay=0.01,
        load_best_model_at_end=True,
        metric_for_best_model="macro_f1",
        greater_is_better=True,
        save_total_limit=2,
        report_to="none",
    )

    trainer = WeightedTrainer(
        model=model,
        args=training_args,
        train_dataset=train_dataset,
        eval_dataset=valid_dataset,
        tokenizer=tokenizer,
        compute_metrics=compute_metrics,
        class_weights=class_weights,
    )

    trainer.train()
    metrics = trainer.evaluate()
    print("Validation metrics:", metrics)

    pred_output = trainer.predict(valid_dataset)
    preds = np.argmax(pred_output.predictions, axis=-1)
    labels = pred_output.label_ids
    all_label_ids = list(range(len(all_labels)))

    report_text = classification_report(
        labels,
        preds,
        labels=all_label_ids,
        target_names=[id_to_label[i] for i in all_label_ids],
        zero_division=0,
    )
    print(report_text)

    trainer.save_model(str(output_dir / "best_clause_classifier_v2"))
    tokenizer.save_pretrained(str(output_dir / "clause_tokenizer_v2"))
    torch.save(model.state_dict(), output_dir / "best_clause_classifier_v2.pt")

    with (output_dir / "label_to_id.json").open("w", encoding="utf-8") as handle:
        json.dump(label_to_id, handle, indent=2)
    with (output_dir / "id_to_label.json").open("w", encoding="utf-8") as handle:
        json.dump(id_to_label, handle, indent=2)
    with (output_dir / "validation_metrics.json").open("w", encoding="utf-8") as handle:
        json.dump(metrics, handle, indent=2)
    with (output_dir / "classification_report.txt").open("w", encoding="utf-8") as handle:
        handle.write(report_text)

    if args.test_file:
        test_df = pd.read_csv(args.test_file)
        test_df = test_df[test_df["clause_label"].isin(label_to_id.keys())].copy()
        test_df["label_id"] = test_df["clause_label"].map(label_to_id)
        test_dataset = tokenize_dataset(test_df, tokenizer, args.max_length)
        test_metrics = trainer.evaluate(eval_dataset=test_dataset, metric_key_prefix="test")
        test_pred_output = trainer.predict(test_dataset)
        test_preds = np.argmax(test_pred_output.predictions, axis=-1)
        test_labels = test_pred_output.label_ids
        test_report_text = classification_report(
            test_labels,
            test_preds,
            labels=all_label_ids,
            target_names=[id_to_label[i] for i in all_label_ids],
            zero_division=0,
        )
        print("Test metrics:", test_metrics)
        print(test_report_text)
        with (output_dir / "test_metrics.json").open("w", encoding="utf-8") as handle:
            json.dump(test_metrics, handle, indent=2)
        with (output_dir / "test_classification_report.txt").open("w", encoding="utf-8") as handle:
            handle.write(test_report_text)

    print(f"Saved artifacts to {output_dir}")


if __name__ == "__main__":
    main()
