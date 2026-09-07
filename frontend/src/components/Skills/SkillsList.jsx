import React from 'react';
import { Plus, RefreshCw, Search, Zap, Code, FileText, BarChart3, PenTool, Shield, Settings } from 'lucide-react';

const CATEGORY_ICONS = {
  research: Search,
  coding: Code,
  document: FileText,
  data_analysis: BarChart3,
  writing: PenTool,
  verification: Shield,
  productivity: Settings,
  general: Zap,
};

const CATEGORY_COLORS = {
  research: 'from-blue-500/20 to-blue-600/10 border-blue-500/30',
  coding: 'from-green-500/20 to-green-600/10 border-green-500/30',
  document: 'from-purple-500/20 to-purple-600/10 border-purple-500/30',
  data_analysis: 'from-orange-500/20 to-orange-600/10 border-orange-500/30',
  writing: 'from-pink-500/20 to-pink-600/10 border-pink-500/30',
  verification: 'from-yellow-500/20 to-yellow-600/10 border-yellow-500/30',
  productivity: 'from-teal-500/20 to-teal-600/10 border-teal-500/30',
  general: 'from-gray-500/20 to-gray-600/10 border-gray-500/30',
};

export function SkillsList({ skills, loading, error, onSelect, onCreate, onRefresh }) {
  return (
    <div>
      <div className="flex items-center justify-between mb-6">
        <div>
          <h1 className="text-2xl font-semibold text-white">Skills</h1>
          <p className="text-sm text-gray-400 mt-1">Reusable capabilities built from agents, tools, and workflows</p>
        </div>
        <div className="flex gap-2">
          <button
            onClick={onRefresh}
            className="p-2 text-gray-400 hover:text-white rounded-lg hover:bg-white/[0.05] transition-colors"
            title="Refresh"
          >
            <RefreshCw className="w-4 h-4" />
          </button>
          <button
            onClick={onCreate}
            className="flex items-center gap-2 px-4 py-2 bg-white/[0.08] hover:bg-white/[0.12] text-white rounded-lg text-sm font-medium transition-colors border border-white/[0.08]"
          >
            <Plus className="w-4 h-4" />
            Create Skill
          </button>
        </div>
      </div>

      {error && (
        <div className="mb-4 p-3 bg-red-500/10 border border-red-500/20 rounded-lg text-red-400 text-sm">
          {error}
        </div>
      )}

      {loading ? (
        <div className="flex items-center justify-center py-12">
          <div className="w-6 h-6 border-2 border-white/20 border-t-white rounded-full animate-spin" />
        </div>
      ) : skills.length === 0 ? (
        <div className="text-center py-12">
          <Zap className="w-12 h-12 text-gray-600 mx-auto mb-3" />
          <p className="text-gray-400">No skills yet</p>
          <p className="text-gray-500 text-sm mt-1">Create your first skill or initialize system skills</p>
        </div>
      ) : (
        <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-4">
          {skills.map((skill) => {
            const Icon = CATEGORY_ICONS[skill.category] || Zap;
            const colorClass = CATEGORY_COLORS[skill.category] || CATEGORY_COLORS.general;
            return (
              <button
                key={skill.id}
                onClick={() => onSelect(skill)}
                className={`text-left p-4 rounded-xl border bg-gradient-to-br ${colorClass} hover:scale-[1.02] transition-all duration-200`}
              >
                <div className="flex items-start justify-between mb-3">
                  <div className="p-2 rounded-lg bg-white/[0.08]">
                    <Icon className="w-4 h-4 text-white" />
                  </div>
                  <div className="flex items-center gap-2">
                    {skill.is_system && (
                      <span className="text-[10px] px-1.5 py-0.5 rounded bg-white/[0.1] text-gray-400 uppercase tracking-wider">System</span>
                    )}
                    <span className={`w-2 h-2 rounded-full ${skill.enabled ? 'bg-green-400' : 'bg-gray-500'}`} />
                  </div>
                </div>
                <h3 className="text-white font-medium text-sm mb-1">{skill.name}</h3>
                <p className="text-gray-400 text-xs line-clamp-2">{skill.description}</p>
                <div className="flex items-center gap-2 mt-3">
                  <span className="text-[10px] px-1.5 py-0.5 rounded bg-white/[0.06] text-gray-400">{skill.category}</span>
                  <span className="text-[10px] px-1.5 py-0.5 rounded bg-white/[0.06] text-gray-400">v{skill.version}</span>
                </div>
              </button>
            );
          })}
        </div>
      )}
    </div>
  );
}
