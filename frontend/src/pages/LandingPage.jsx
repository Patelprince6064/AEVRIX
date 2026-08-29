import Navbar from '../components/landing/Navbar';
import Hero from '../components/landing/Hero';
import Philosophy from '../components/landing/Philosophy';
import Capabilities from '../components/landing/Capabilities';
import CapabilityStatus from '../components/landing/CapabilityStatus';
import HowItWorks from '../components/landing/HowItWorks';
import Architecture from '../components/landing/Architecture';
import MultiAgent from '../components/landing/MultiAgent';
import Memory from '../components/landing/Memory';
import RAG from '../components/landing/RAG';
import UseCases from '../components/landing/UseCases';
import Security from '../components/landing/Security';
import Verification from '../components/landing/Verification';
import AutonomousDemo from '../components/landing/AutonomousDemo';
import Roadmap from '../components/landing/Roadmap';
import Technology from '../components/landing/Technology';
import FAQ from '../components/landing/FAQ';
import CTA from '../components/landing/CTA';
import Footer from '../components/landing/Footer';
import useScrollReveal from '../hooks/useScrollReveal';

function LandingPage() {
  useScrollReveal();

  return (
    <div className="nova-bg">
      <Navbar />
      <Hero />
      <div className="section-divider" />
      <Philosophy />
      <Capabilities />
      <CapabilityStatus />
      <div className="section-divider" />
      <HowItWorks />
      <Architecture />
      <MultiAgent />
      <div className="section-divider" />
      <Memory />
      <RAG />
      <div className="section-divider" />
      <UseCases />
      <Security />
      <Verification />
      <div className="section-divider" />
      <AutonomousDemo />
      <Roadmap />
      <Technology />
      <div className="section-divider" />
      <FAQ />
      <CTA />
      <Footer />
    </div>
  );
}

export default LandingPage;
