import React, { createContext, useContext, useState, useEffect, useCallback, useRef } from 'react';
import { api, ApiError } from '../services/api';

const ChatContext = createContext(null);

export function ChatProvider({ children }) {
  const [conversations, setConversations] = useState([]);
  const [activeConversationId, setActiveConversationId] = useState(null);
  const [activeConversation, setActiveConversation] = useState(null);
  const [isStreaming, setIsStreaming] = useState(false);
  const [streamingContent, setStreamingContent] = useState('');
  const [activeToolCalls, setActiveToolCalls] = useState([]);
  const [agentActivity, setAgentActivity] = useState(null);
  const [isLoadingList, setIsLoadingList] = useState(true);
  const [isLoadingChat, setIsLoadingChat] = useState(false);
  const [error, setError] = useState(null);
  const [searchQuery, setSearchQuery] = useState('');

  const abortControllerRef = useRef(null);

  const loadConversations = useCallback(async () => {
    const token = localStorage.getItem('nova_token');
    const user = localStorage.getItem('nova_user');
    if (!token && !user) {
      setIsLoadingList(false);
      return [];
    }
    try {
      setIsLoadingList(true);
      const list = await api.listConversations();
      setConversations(list);
      return list;
    } catch (err) {
      if (err.status === 401) {
        localStorage.removeItem('nova_token');
        localStorage.removeItem('nova_user');
        setConversations([]);
        return [];
      }
      console.error('Failed to load conversations:', err);
      setError(err.message || 'Failed to load conversations.');
      return [];
    } finally {
      setIsLoadingList(false);
    }
  }, []);

  useEffect(() => {
    loadConversations();
  }, [loadConversations]);

  const loadActiveConversation = useCallback(async (id) => {
    if (!id) {
      setActiveConversation(null);
      return;
    }

    try {
      setIsLoadingChat(true);
      setError(null);
      const data = await api.getConversation(id);
      setActiveConversation(data);
    } catch (err) {
      console.error(`Failed to load conversation ${id}:`, err);
      setError(err.message || 'Failed to load conversation details.');
      setActiveConversation(null);
    } finally {
      setIsLoadingChat(false);
    }
  }, []);

  useEffect(() => {
    if (activeConversationId) {
      loadActiveConversation(activeConversationId);
    } else {
      setActiveConversation(null);
    }
  }, [activeConversationId, loadActiveConversation]);

  const createNewChat = useCallback(async () => {
    try {
      setError(null);
      const newConv = await api.createConversation('New Chat');
      setConversations((prev) => [newConv, ...prev]);
      setActiveConversationId(newConv.id);
      setActiveConversation({ ...newConv, messages: [] });
      return newConv;
    } catch (err) {
      setError(err.message || 'Could not create a new conversation.');
      throw err;
    }
  }, []);

  const selectConversation = useCallback((id) => {
    if (isStreaming) {
      abortControllerRef.current?.abort();
      setIsStreaming(false);
      setStreamingContent('');
      setActiveToolCalls([]);
      setAgentActivity(null);
    }
    setActiveConversationId(id);
  }, [isStreaming]);

  const renameConversation = useCallback(async (id, newTitle) => {
    if (!newTitle.trim()) return;
    try {
      const updated = await api.updateConversation(id, newTitle);
      setConversations((prev) =>
        prev.map((c) => (c.id === id ? { ...c, title: updated.title, updated_at: updated.updated_at } : c))
      );
      if (activeConversationId === id) {
        setActiveConversation((prev) => (prev ? { ...prev, title: updated.title } : null));
      }
    } catch (err) {
      setError(err.message || 'Failed to rename conversation.');
      throw err;
    }
  }, [activeConversationId]);

  const deleteConversation = useCallback(async (id) => {
    try {
      await api.deleteConversation(id);
      setConversations((prev) => prev.filter((c) => c.id !== id));
      if (activeConversationId === id) {
        setActiveConversationId(null);
        setActiveConversation(null);
      }
    } catch (err) {
      setError(err.message || 'Failed to delete conversation.');
      throw err;
    }
  }, [activeConversationId]);

  const stopStreaming = useCallback(() => {
    if (abortControllerRef.current) {
      abortControllerRef.current.abort();
      abortControllerRef.current = null;
    }
    setIsStreaming(false);
  }, []);

  const cancelTask = useCallback(async (taskId) => {
    if (!taskId) return;
    try {
      await api.cancelAgentTask(taskId);
      setAgentActivity((prev) => prev ? { ...prev, status: 'cancelled' } : null);
    } catch (err) {
      console.warn('Task cancellation request notice:', err);
    }
  }, []);

  const sendMessage = useCallback(async (messageText) => {
    if (!messageText.trim() || isStreaming) return;

    let targetConvId = activeConversationId;

    if (!targetConvId) {
      try {
        const newConv = await createNewChat();
        targetConvId = newConv.id;
      } catch (err) {
        return;
      }
    }

    const optimisticUserMsg = {
      id: 'temp-user-' + Date.now(),
      conversation_id: targetConvId,
      role: 'user',
      content: messageText.trim(),
      created_at: new Date().toISOString(),
    };

    setActiveConversation((prev) => {
      if (!prev) return { id: targetConvId, title: 'New Chat', messages: [optimisticUserMsg] };
      return {
        ...prev,
        messages: [...(prev.messages || []), optimisticUserMsg],
      };
    });

    setIsStreaming(true);
    setStreamingContent('');
    setActiveToolCalls([]);
    setAgentActivity(null);
    setError(null);

    abortControllerRef.current = new AbortController();

    let fullAccumulated = '';
    const currentToolCallsMap = new Map();
    const currentArtifacts = [];
    let currentActivity = {
      taskId: null,
      status: 'planning',
      plan: null,
      currentStep: 0,
      steps: [],
      observations: [],
      error: null,
    };
    let currentDocumentSources = [];

    await api.streamChat({
      conversationId: targetConvId,
      message: messageText.trim(),
      signal: abortControllerRef.current.signal,
      onChunk: (chunk) => {
        fullAccumulated += chunk;
        setStreamingContent(fullAccumulated);
      },
      onToolEvent: (event) => {
        const tc = event.tool_call || {};
        const callId = tc.id || tc.name || 'tool-' + Date.now();

        if (event.type === 'tool_call_start' || event.type === 'tool_execution_start') {
          currentToolCallsMap.set(callId, {
            toolCall: tc,
            status: 'running',
          });
        } else if (event.type === 'tool_execution_complete') {
          currentToolCallsMap.set(callId, {
            toolCall: tc,
            toolResult: event.tool_result,
            status: 'completed',
          });
          // Extract artifact data from generate_document tool results
          const result = event.tool_result;
          if (result?.output?.artifact_id && result.output.status === 'ready') {
            const exists = currentArtifacts.find(a => a.artifact_id === result.output.artifact_id);
            if (!exists) {
              currentArtifacts.push({
                artifact_id: result.output.artifact_id,
                filename: result.output.filename,
                format: result.output.format,
                title: result.output.title,
                size_bytes: result.output.size_bytes,
                status: result.output.status,
                verification_score: result.output.verification_score,
              });
            }
          }
        } else if (event.type === 'tool_execution_error') {
          currentToolCallsMap.set(callId, {
            toolCall: tc,
            toolResult: event.tool_result,
            error: event.error,
            status: 'failed',
          });
        }

        setActiveToolCalls(Array.from(currentToolCallsMap.values()));
      },
      onAgentEvent: (event) => {
        if (event.type === 'document_sources' && event.sources) {
          currentDocumentSources = event.sources;
          return;
        }

        if (event.task_id && !currentActivity.taskId) {
          currentActivity.taskId = event.task_id;
        }

        if (event.type === 'agent_start' || event.type === 'planning_start' || event.type === 'planning_started' || event.type === 'orchestration_started') {
          currentActivity.status = 'planning';
        } else if (event.type === 'planning_complete' || event.type === 'planning_completed' || event.type === 'execution_started') {
          currentActivity.status = 'executing';
          if (event.plan) {
            currentActivity.plan = event.plan;
            currentActivity.steps = event.plan?.steps || [];
          } else if (event.graph?.nodes) {
            currentActivity.steps = Object.values(event.graph.nodes).map((n, i) => ({
              id: i + 1,
              description: n.task_description,
              status: n.status || 'pending',
            }));
          }
        } else if (event.type === 'agent_step_start') {
          currentActivity.currentStep = event.step_number;
          if (currentActivity.plan?.steps) {
            currentActivity.plan.steps = currentActivity.plan.steps.map((s) =>
              s.id === event.step_number && s.status === 'pending'
                ? { ...s, status: 'in_progress' }
                : s
            );
          }
        } else if (event.type === 'task_started') {
          currentActivity.status = 'executing';
          if (currentActivity.steps) {
            currentActivity.steps = currentActivity.steps.map((s) =>
              s.description === event.description ? { ...s, status: 'in_progress' } : s
            );
          }
        } else if (event.type === 'task_completed') {
          if (currentActivity.steps) {
            currentActivity.steps = currentActivity.steps.map((s) =>
              s.id === event.task_id || s.description === event.description ? { ...s, status: 'completed' } : s
            );
          }
        } else if (event.type === 'observation_received' && event.observation) {
          currentActivity.observations = [
            ...currentActivity.observations,
            event.observation,
          ];
          if (currentActivity.plan?.steps && event.step_number) {
            currentActivity.plan.steps = currentActivity.plan.steps.map((s) =>
              s.id === event.step_number
                ? { ...s, status: 'completed', result: event.observation.output }
                : s
            );
          }
        } else if (event.type === 'plan_updated' && event.plan) {
          currentActivity.plan = event.plan;
          currentActivity.steps = event.plan?.steps || [];
        } else if (event.type === 'orchestration_started' || event.type === 'orchestration_completed' || event.type === 'orchestration_failed' || event.type === 'orchestration_cancelled') {
          currentActivity.status = event.type === 'orchestration_completed' ? 'completed' : event.type === 'orchestration_failed' ? 'failed' : event.type === 'orchestration_cancelled' ? 'cancelled' : 'executing';
        } else if (event.type === 'multi_agent_step') {
          if (currentActivity.steps) {
            currentActivity.steps = currentActivity.steps.map((s) =>
              s.description === event.description || s.id === event.step ? { ...s, status: event.status } : s
            );
          }
        } else if (event.type === 'multi_agent_verification') {
          currentActivity.verification = { confidence: event.confidence, issues: event.issues };
        } else if (event.type === 'verification_started') {
          currentActivity.verification = { status: 'running' };
        } else if (event.type === 'verification_completed') {
          currentActivity.verification = { status: 'completed', confidence: event.confidence, issues: event.issues };
        } else if (event.type === 'agent_completed' || event.type === 'orchestration_completed') {
          currentActivity.status = 'completed';
          if (currentActivity.plan?.steps) {
            currentActivity.plan.steps = currentActivity.plan.steps.map((s) =>
              s.status === 'pending' || s.status === 'in_progress'
                ? { ...s, status: 'completed' }
                : s
            );
          }
        } else if (event.type === 'agent_failed' || event.type === 'orchestration_failed') {
          currentActivity.status = event.status || 'failed';
          currentActivity.error = event.error;
        } else if (event.type === 'agent_cancelled' || event.type === 'orchestration_cancelled') {
          currentActivity.status = 'cancelled';
        }

        setAgentActivity({ ...currentActivity });
      },
      onDone: (donePayload) => {
        setIsStreaming(false);
        setStreamingContent('');
        const finalTools = Array.from(currentToolCallsMap.values());
        if (currentActivity.status === 'planning' || currentActivity.status === 'executing') {
          currentActivity.status = 'completed';
        }
        const finalActivity = currentActivity.plan || currentActivity.steps?.length || currentActivity.status ? { ...currentActivity } : null;

        setActiveToolCalls([]);
        setAgentActivity(null);

        const finalContent = fullAccumulated || donePayload.content || '';

        const assistantMsg = {
          id: donePayload.message_id || 'assistant-' + Date.now(),
          conversation_id: targetConvId,
          role: 'assistant',
          content: finalContent,
          toolExecutions: finalTools,
          agentActivity: finalActivity,
          documentSources: currentDocumentSources.length > 0 ? currentDocumentSources : undefined,
          artifacts: currentArtifacts.length > 0 ? [...currentArtifacts] : undefined,
          created_at: new Date().toISOString(),
        };

        setActiveConversation((prev) => {
          if (!prev) return null;
          return {
            ...prev,
            messages: [...(prev.messages || []), assistantMsg],
          };
        });

        loadConversations();
      },
      onError: (streamError) => {
        setIsStreaming(false);
        setStreamingContent('');
        setActiveToolCalls([]);
        setAgentActivity(null);
        setError(streamError.message || 'Error occurred during streaming.');
      },
    });
  }, [activeConversationId, isStreaming, createNewChat, loadConversations]);

  const value = {
    conversations,
    activeConversationId,
    activeConversation,
    isStreaming,
    streamingContent,
    activeToolCalls,
    agentActivity,
    isLoadingList,
    isLoadingChat,
    error,
    setError,
    searchQuery,
    setSearchQuery,
    createNewChat,
    selectConversation,
    renameConversation,
    deleteConversation,
    sendMessage,
    stopStreaming,
    cancelTask,
    refreshConversations: loadConversations,
  };

  return <ChatContext.Provider value={value}>{children}</ChatContext.Provider>;
}

export function useChatContext() {
  const context = useContext(ChatContext);
  if (!context) {
    throw new Error('useChatContext must be used within a ChatProvider');
  }
  return context;
}
