import React from 'react';

export function AuraBackground() {
  return (
    <div className="fixed inset-0 pointer-events-none z-0 overflow-hidden bg-black">
      {/* Deep dark base grid overlay for depth */}
      <div 
        className="absolute inset-0 opacity-[0.15]" 
        style={{
          backgroundImage: `radial-gradient(rgba(255, 255, 255, 0.12) 1px, transparent 1px)`,
          backgroundSize: '32px 32px'
        }}
      />

      {/* Top-Right Cyan/Blue Aura Orb */}
      <div 
        className="absolute -top-[15%] -right-[10%] w-[650px] h-[650px] rounded-full blur-[140px] opacity-25 bg-gradient-to-br from-cyan-500 via-blue-600 to-transparent animate-aura-float-1"
      />

      {/* Center-Left Violet/Purple Aura Orb */}
      <div 
        className="absolute top-[25%] -left-[15%] w-[700px] h-[700px] rounded-full blur-[160px] opacity-25 bg-gradient-to-tr from-purple-600 via-indigo-600 to-pink-600 animate-aura-float-2"
      />

      {/* Bottom Center Deep Indigo/Cyan Aura Orb */}
      <div 
        className="absolute -bottom-[20%] left-[20%] w-[800px] h-[600px] rounded-full blur-[150px] opacity-20 bg-gradient-to-t from-indigo-700 via-purple-900 to-cyan-700 animate-aura-float-3"
      />

      {/* Subtle vignette shadow around the screen edges */}
      <div className="absolute inset-0 bg-[radial-gradient(ellipse_at_center,transparent_0%,rgba(0,0,0,0.75)_100%)] pointer-events-none" />
    </div>
  );
}
