import React, { useState, useEffect, useCallback } from 'react';
import { SkillsList } from '../components/Skills/SkillsList';
import { SkillDetail } from '../components/Skills/SkillDetail';
import { SkillCreator } from '../components/Skills/SkillCreator';
import { SkillExecution } from '../components/Skills/SkillExecution';
import { SkillDiscovery } from '../components/Skills/SkillDiscovery';

export function SkillsPage() {
  const [view, setView] = useState('list');
  const [selectedSkill, setSelectedSkill] = useState(null);
  const [skills, setSkills] = useState([]);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState('');
  const [executionResult, setExecutionResult] = useState(null);

  const loadSkills = useCallback(async () => {
    setLoading(true);
    setError('');
    try {
      const token = localStorage.getItem('nova_token');
      const headers = { 'Content-Type': 'application/json' };
      if (token) headers['Authorization'] = `Bearer ${token}`;
      const res = await fetch('/api/skills', { headers });
      if (!res.ok) throw new Error('Failed to load skills');
      const data = await res.json();
      setSkills(data.items || []);
    } catch (err) {
      setError(err.message);
    } finally {
      setLoading(false);
    }
  }, []);

  useEffect(() => {
    if (view === 'list') loadSkills();
  }, [view, loadSkills]);

  const handleSelectSkill = (skill) => {
    setSelectedSkill(skill);
    setView('detail');
  };

  const handleExecuteSkill = (result) => {
    setExecutionResult(result);
    setView('execution');
  };

  const handleCreateSkill = () => {
    setView('create');
  };

  const handleSkillCreated = () => {
    setView('list');
    loadSkills();
  };

  return (
    <div className="flex-1 overflow-y-auto p-6">
      <div className="max-w-5xl mx-auto">
        {view === 'list' && (
          <SkillsList
            skills={skills}
            loading={loading}
            error={error}
            onSelect={handleSelectSkill}
            onCreate={handleCreateSkill}
            onRefresh={loadSkills}
          />
        )}
        {view === 'detail' && selectedSkill && (
          <SkillDetail
            skill={selectedSkill}
            onBack={() => setView('list')}
            onExecute={handleExecuteSkill}
            onRefresh={loadSkills}
          />
        )}
        {view === 'create' && (
          <SkillCreator
            onBack={() => setView('list')}
            onCreated={handleSkillCreated}
          />
        )}
        {view === 'execution' && executionResult && (
          <SkillExecution
            result={executionResult}
            onBack={() => setView('list')}
          />
        )}
      </div>
    </div>
  );
}
