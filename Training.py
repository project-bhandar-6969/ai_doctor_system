import os
import pickle
import numpy as np
import pandas as pd
import torch
import torch.nn as nn
from torch.utils.data import DataLoader, TensorDataset
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.preprocessing import LabelEncoder
from sklearn.model_selection import train_test_split
from sklearn.metrics import accuracy_score, classification_report

from Model import SymptomClassifier

DATA_PATH     = "data/symptoms_dataset.csv"
SAVE_DIR      = "saved_model"
EPOCHS        = 120
BATCH_SIZE    = 32
LEARNING_RATE = 5e-4
WEIGHT_DECAY  = 1e-4
TEST_SIZE     = 0.15
RANDOM_SEED   = 42
MAX_FEATURES  = 800
PATIENCE      = 20
os.makedirs(SAVE_DIR, exist_ok=True)
torch.manual_seed(RANDOM_SEED)
np.random.seed(RANDOM_SEED)


print("\n" + "="*55)
print("  STEP 1: Loading Dataset")
print("="*55)

df = pd.read_csv(DATA_PATH).dropna()
df["symptom_text"] = df["symptom_text"].str.lower().str.strip()

print(f"  Total samples : {len(df)}")
print(f"  Classes       : {sorted(df['specialty'].unique().tolist())}")
print(f"\n  Class distribution:")
print(df["specialty"].value_counts().to_string())


print("\n" + "="*55)
print("  STEP 2: TF-IDF Feature Extraction")
print("="*55)

vectorizer = TfidfVectorizer(
    max_features  = MAX_FEATURES,
    ngram_range   = (1, 3),
    sublinear_tf  = True,
    min_df        = 1,
    analyzer      = "word",
    token_pattern = r"[a-z][a-z]+"
)

X = vectorizer.fit_transform(df["symptom_text"]).toarray().astype(np.float32)

label_encoder = LabelEncoder()
y = label_encoder.fit_transform(df["specialty"])

print(f"  Feature vector size : {X.shape[1]}")
print(f"  Number of classes   : {len(label_encoder.classes_)}")
print(f"  Classes             : {label_encoder.classes_.tolist()}")




print("\n" + "="*55)
print("  STEP 3: Splitting Data")
print("="*55)

X_train, X_test, y_train, y_test = train_test_split(
    X, y,
    test_size    = TEST_SIZE,
    random_state = RANDOM_SEED,
    stratify     = y
)

print(f"  Train samples : {len(X_train)}")
print(f"  Test  samples : {len(X_test)}")


X_train_t = torch.tensor(X_train)
y_train_t = torch.tensor(y_train, dtype=torch.long)
X_test_t  = torch.tensor(X_test)
y_test_t  = torch.tensor(y_test,  dtype=torch.long)

train_ds = TensorDataset(X_train_t, y_train_t)
train_dl = DataLoader(train_ds, batch_size=BATCH_SIZE, shuffle=True, drop_last=False)





print("\n" + "="*55)
print("  STEP 4: Building Model")
print("="*55)

input_dim   = X.shape[1]
num_classes = len(label_encoder.classes_)

model     = SymptomClassifier(input_dim, num_classes)
criterion = nn.CrossEntropyLoss(label_smoothing=0.05)
optimizer = torch.optim.AdamW(
    model.parameters(),
    lr           = LEARNING_RATE,
    weight_decay = WEIGHT_DECAY
)
scheduler = torch.optim.lr_scheduler.CosineAnnealingLR(
    optimizer, T_max=EPOCHS, eta_min=1e-6
)

total_params = sum(p.numel() for p in model.parameters())
print(f"  Model parameters : {total_params:,}")
print(f"  Input dimension  : {input_dim}")
print(f"  Output classes   : {num_classes}")




print("\n" + "="*55)
print("  STEP 5: Training")
print("="*55)

best_test_acc   = 0.0
best_state_dict = None
no_improve      = 0

for epoch in range(1, EPOCHS + 1):
    model.train()
    epoch_loss = 0.0

    for X_batch, y_batch in train_dl:
        optimizer.zero_grad()
        loss = criterion(model(X_batch), y_batch)
        loss.backward()
        nn.utils.clip_grad_norm_(model.parameters(), max_norm=1.0)
        optimizer.step()
        epoch_loss += loss.item()

    scheduler.step()

    if epoch % 10 == 0 or epoch == 1:
        model.eval()
        with torch.no_grad():
            preds = model(X_test_t).argmax(dim=1).numpy()
        acc = accuracy_score(y_test, preds)

        marker = ""
        if acc > best_test_acc:
            best_test_acc   = acc
            best_state_dict = {k: v.clone() for k, v in model.state_dict().items()}
            no_improve      = 0
            marker          = "  ← best"
        else:
            no_improve += 10

        avg_loss = epoch_loss / len(train_dl)
        print(f"  Epoch [{epoch:3d}/{EPOCHS}]  Loss: {avg_loss:.4f}  "
              f"Test Acc: {acc*100:.1f}%{marker}")

        if no_improve >= PATIENCE:
            print(f"\n  Early stopping at epoch {epoch} (no improvement for {PATIENCE} epochs)")
            break

    model.train()





print("\n" + "="*55)
print("  STEP 6: Final Evaluation")
print("="*55)

if best_state_dict:
    model.load_state_dict(best_state_dict)

model.eval()
with torch.no_grad():
    logits      = model(X_test_t)
    probs       = torch.softmax(logits, dim=1)
    preds       = logits.argmax(dim=1).numpy()
    confidences = probs.max(dim=1).values.numpy()

acc = accuracy_score(y_test, preds)
print(f"\n  Test Accuracy        : {acc * 100:.2f}%")
print(f"  Mean Confidence      : {confidences.mean()*100:.1f}%")
print(f"  Best Epoch Accuracy  : {best_test_acc * 100:.2f}%")
print()
print("  Classification Report:")
print(classification_report(
    y_test, preds,
    target_names=label_encoder.classes_
))





print("="*55)
print("  STEP 7: Saving Model & Artifacts")
print("="*55)

torch.save(model.state_dict(), os.path.join(SAVE_DIR, "symptom_model.pth"))

model_config = {"input_dim": input_dim, "num_classes": num_classes}
with open(os.path.join(SAVE_DIR, "model_config.pkl"), "wb") as f:
    pickle.dump(model_config, f)

with open(os.path.join(SAVE_DIR, "vectorizer.pkl"), "wb") as f:
    pickle.dump(vectorizer, f)

with open(os.path.join(SAVE_DIR, "label_encoder.pkl"), "wb") as f:
    pickle.dump(label_encoder, f)

print(f"\n  Saved to '{SAVE_DIR}/' :")
for fname in ["symptom_model.pth", "model_config.pkl", "vectorizer.pkl", "label_encoder.pkl"]:
    path = os.path.join(SAVE_DIR, fname)
    size = os.path.getsize(path) // 1024
    print(f"    {fname}  ({size} KB)")

print(f"\n  ✅ Training complete!  Final accuracy: {acc*100:.2f}%")
print("="*55 + "\n")