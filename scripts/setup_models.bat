@echo off
title Sovereign AI Workbench - Ollama Model Preparation
color 0A
cls
echo ==============================================================================
echo        SOVEREIGN AI WORKBENCH - PRE-OFFLINE MODEL DOWNLOAD SCRIPT
echo ==============================================================================
echo [INFO] Please run this script while Internet connection is active.
echo [INFO] Once all 4 models are downloaded locally, disconnect the Internet.
echo ==============================================================================
echo.

echo [1/4] Pulling General Reasoning Model: qwen3:8b ...
ollama pull qwen3:8b

echo.
echo [2/4] Pulling Coding and Agent Planner Model: qwen2.5-coder:7b ...
ollama pull qwen2.5-coder:7b

echo.
echo [3/4] Pulling Multimodal Vision Model: qwen2.5vl:3b ...
ollama pull qwen2.5vl:3b

echo.
echo [4/4] Pulling RAG Vector Embedding Model: nomic-embed-text ...
ollama pull nomic-embed-text

echo.
echo ==============================================================================
echo [SUCCESS] All local models downloaded and cached in Ollama!
echo [READY] You can now safely DISCONNECT the Internet and start the Workbench.
echo ==============================================================================
pause
