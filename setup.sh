#!/bin/bash

# setup.sh - تثبيت بيئة المشروع على Termux
# التشغيل: bash setup.sh

echo "=========================================="
echo "🚀 تثبيت بيئة AI Agent لطبيب التغذية"
echo "=========================================="

# تحديث الحزم
echo "📦 تحديث الحزم..."


# تثبيت SQLite
echo "🗄️ تثبيت SQLite..."
pkg install sqlite -y


# تثبيت Ollama (النموذج المحلي)
echo "🤖 تثبيت Ollama..."
pkg install ollama -y

# تثبيت مكتبات Python
echo "📚 تثبيت مكتبات Python..."
pip install --upgrade pip
pip install fastapi uvicorn pydantic requests
pip install python-dotenv pyyaml
pip install aiosqlite

# سحب نموذج Llama 3.2 (خفيف - 3B)
echo "🔄 تحميل نموذج Llama 3.2 (قد يستغرق دقائق)..."
ollama pull llama3.2:3b

# إنشاء مجلدات إضافية إذا لم توجد
echo "📁 إنشاء المجلدات..."
mkdir -p logs/audit logs/fallback
mkdir -p patients/patient_001/history

echo "=========================================="
echo "✅ التثبيت اكتمل!"
echo "=========================================="
echo "لتشغيل المشروع:"
echo "1. افتح محطة جديدة: ollama serve"
echo "2. ثم: python main.py --patient patient_001"
echo "=========================================="