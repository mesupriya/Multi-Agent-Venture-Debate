import React, { useState, useRef, useEffect } from 'react';
import { 
  Flame, 
  Shield, 
  Scale, 
  ArrowRight, 
  Search, 
  Sparkles, 
  RefreshCw, 
  AlertCircle, 
  CheckCircle2, 
  BookOpen,
  ArrowUpRight,
  HelpCircle,
  Layers,
  ArrowLeft,
  FileText,
  Eye,
  Check,
  Pause,
  Play,
  SkipForward,
  RotateCcw
} from 'lucide-react';

export default function App() {
  const [idea, setIdea] = useState("");
  const [step, setStep] = useState(1); // 1: Input, 1.5: Discovery, 2: Blueprint, 2.5: Overview, 3: Debate/Verdict
  const [isLoading, setIsLoading] = useState(false);
  const [error, setError] = useState("");
  
  // Guided Discovery questions state
  const [questions, setQuestions] = useState([]);
  const [answers, setAnswers] = useState({});
  
  // Blueprint & Prototype state
  const [blueprint, setBlueprint] = useState(null);
  const [prototype, setPrototype] = useState(null);
  
  // Overview state
  const [overview, setOverview] = useState(null);
  
  // Interactive Debate state
  const [rounds, setRounds] = useState([]); // Array of round objects
  const [messages, setMessages] = useState([]); // Chronological debate thread
  const [currentRoundIndex, setCurrentRoundIndex] = useState(0);
  const [progressMsg, setProgressMsg] = useState("");
  const [verdict, setVerdict] = useState(null);
  
  // Debate Control States
  const [isPaused, setIsPaused] = useState(false);
  const [autoContinue, setAutoContinue] = useState(false); // If true, ignore deadlock pauses
  const [waitingForUserInput, setWaitingForUserInput] = useState(false);
  const [userComment, setUserComment] = useState("");
  const [selectedWinner, setSelectedWinner] = useState(""); // defender, attacker, tie

  const isPausedRef = useRef(false);
  const currentRoundIndexRef = useRef(0);
  const roundsRef = useRef([]);
  const debateBottomRef = useRef(null);

  // Sync refs to avoid stale closure issues in async loops
  useEffect(() => {
    isPausedRef.current = isPaused;
  }, [isPaused]);

  useEffect(() => {
    currentRoundIndexRef.current = currentRoundIndex;
  }, [currentRoundIndex]);

  useEffect(() => {
    roundsRef.current = rounds;
  }, [rounds]);

  // Auto scroll
  useEffect(() => {
    if (step === 3 && debateBottomRef.current) {
      debateBottomRef.current.scrollIntoView({ behavior: 'smooth' });
    }
  }, [step, rounds, verdict, progressMsg, waitingForUserInput, messages]);

  // Step 1 -> Discovery Check
  const handleStartDiscovery = async (e) => {
    if (e) e.preventDefault();
    if (!idea.trim()) return;
    
    setIsLoading(true);
    setError("");
    
    try {
      const response = await fetch('http://localhost:8000/api/discovery/start', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ idea })
      });
      
      if (!response.ok) {
        throw new Error("Failed to start discovery process.");
      }
      
      const data = await response.json();
      
      if (data.is_vague) {
        setQuestions(data.questions || []);
        const initialAnswers = {};
        (data.questions || []).forEach(q => {
          initialAnswers[q.id] = "";
        });
        setAnswers(initialAnswers);
        setStep(1.5);
      } else {
        setBlueprint(data.blueprint);
        setPrototype(data.prototype);
        setStep(2);
      }
    } catch (err) {
      setError(err.message || "An error occurred starting the discovery process.");
    } finally {
      setIsLoading(false);
    }
  };

  // Step 1.5 -> Submit Answers
  const handleSubmitAnswers = async (e) => {
    if (e) e.preventDefault();
    setIsLoading(true);
    setError("");

    const formattedAnswers = questions.map(q => ({
      question: q.text,
      answer: answers[q.id] || "Not answered"
    }));

    try {
      const response = await fetch('http://localhost:8000/api/discovery/submit', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({
          idea,
          answers: formattedAnswers
        })
      });

      if (!response.ok) {
        throw new Error("Failed to generate blueprint from answers.");
      }

      const data = await response.json();
      setBlueprint(data.blueprint);
      setPrototype(data.prototype);
      setStep(2);
    } catch (err) {
      setError(err.message || "Error generating blueprint.");
    } finally {
      setIsLoading(false);
    }
  };

  // Step 2 -> Step 2.5: Get Overview
  const handleGetOverview = async () => {
    setIsLoading(true);
    setError("");

    try {
      const response = await fetch('http://localhost:8000/api/overview', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({
          idea,
          blueprint
        })
      });

      if (!response.ok) {
        throw new Error("Failed to compile overview.");
      }

      const data = await response.json();
      setOverview(data);
      setStep(2.5);
    } catch (err) {
      setError(err.message || "Error compiling overview.");
    } finally {
      setIsLoading(false);
    }
  };

  // Step 2.5 -> Step 3: Start Interactive Debate Loop
  const handleStartDebate = () => {
    setStep(3);
    setIsLoading(true);
    setIsPaused(false);
    setWaitingForUserInput(false);
    setRounds([]);
    setMessages([]);
    setCurrentRoundIndex(0);
    setVerdict(null);
    setError("");
    
    // Start first round
    setTimeout(() => runDebateRound(0), 100);
  };

  const delay = (ms) => new Promise(resolve => setTimeout(resolve, ms));

  const appendMessage = (msg) => {
    setMessages(prev => {
      if (prev.some(m => m.id === msg.id)) return prev;
      return [...prev, msg];
    });
  };

  // The Core Async Round Runner
  const runDebateRound = async (roundIdx) => {
    const totalTopics = overview?.battle_topics?.length || 6;
    if (roundIdx >= totalTopics) {
      // All rounds completed!
      setIsLoading(false);
      setProgressMsg("All debate points completed. Synthesizing final judgment...");
      await generateFinalJudgment();
      return;
    }

    setCurrentRoundIndex(roundIdx);
    setIsLoading(true);

    const topic = overview.battle_topics[roundIdx];

    // Initialize round if not exists
    let currentRound = roundsRef.current[roundIdx];
    if (!currentRound) {
      currentRound = {
        topic_name: topic.topic,
        topic_description: topic.description,
        defender: null,
        attacker: null,
        rebuttal: "",
        counter: "",
        final_response: "",
        evaluation: null,
        user_decision: "none",
        user_comment: ""
      };
      setRounds(prev => {
        const updated = [...prev];
        updated[roundIdx] = currentRound;
        return updated;
      });
      roundsRef.current[roundIdx] = currentRound;
    }

    try {
      // Step 1: Defender Claim
      if (!currentRound.defender) {
        setProgressMsg(`Round ${roundIdx + 1}: Defender preparing claim for "${topic.topic}"...`);
        const res = await fetch('http://localhost:8000/api/debate/defender/claim', {
          method: 'POST',
          headers: { 'Content-Type': 'application/json' },
          body: JSON.stringify({
            blueprint,
            topic_name: topic.topic,
            topic_description: topic.description,
            round_index: roundIdx,
            previous_rounds_history: roundsRef.current.slice(0, roundIdx)
          })
         });
         if (!res.ok) throw new Error("Defender claim failed.");
         const claim = await res.json();
         currentRound.defender = claim;
         setRounds(prev => {
           const updated = [...prev];
           updated[roundIdx] = { ...currentRound };
           return updated;
         });

         appendMessage({
           id: `claim-${roundIdx}`,
           sender: 'defender',
           name: `${blueprint.name || 'Founder'} (Defender Claim)`,
           title: claim.title,
           text: claim.content,
           citations: claim.citations
         });

         await delay(1200);
      }

      if (isPausedRef.current) {
        setIsLoading(false);
        setProgressMsg("Debate paused. Click resume to continue.");
        return;
      }

      // Step 2: Attacker Attack
      if (!currentRound.attacker) {
        setProgressMsg(`Round ${roundIdx + 1}: Attacker analyzing and challenging...`);
        const res = await fetch('http://localhost:8000/api/debate/attacker/attack', {
          method: 'POST',
          headers: { 'Content-Type': 'application/json' },
          body: JSON.stringify({
            blueprint,
            topic_name: topic.topic,
            defender_claim: currentRound.defender,
            round_index: roundIdx,
            previous_rounds_history: roundsRef.current.slice(0, roundIdx)
          })
        });
        if (!res.ok) throw new Error("Attacker attack failed.");
        const attack = await res.json();
        currentRound.attacker = attack;
        setRounds(prev => {
          const updated = [...prev];
          updated[roundIdx] = { ...currentRound };
          return updated;
        });

        appendMessage({
          id: `attack-${roundIdx}`,
          sender: 'attacker',
          name: 'Skeptical VC (Attacker Attack)',
          title: attack.title,
          text: attack.content,
          citations: attack.citations
        });

        await delay(1200);
      }

      if (isPausedRef.current) {
        setIsLoading(false);
        setProgressMsg("Debate paused. Click resume to continue.");
        return;
      }

      // Step 3: Defender Rebuttal
      if (!currentRound.rebuttal) {
        setProgressMsg(`Round ${roundIdx + 1}: Defender preparing response...`);
        const res = await fetch('http://localhost:8000/api/debate/defender/rebuttal', {
          method: 'POST',
          headers: { 'Content-Type': 'application/json' },
          body: JSON.stringify({
            defender_claim: currentRound.defender,
            attacker_attack: currentRound.attacker
          })
        });
        if (!res.ok) throw new Error("Defender rebuttal failed.");
        const rebuttalData = await res.json();
        currentRound.rebuttal = rebuttalData.rebuttal;
        setRounds(prev => {
          const updated = [...prev];
          updated[roundIdx] = { ...currentRound };
          return updated;
        });

        appendMessage({
          id: `rebuttal-${roundIdx}`,
          sender: 'defender',
          name: `${blueprint.name || 'Founder'} (Defender Rebuttal)`,
          text: rebuttalData.rebuttal
        });

        await delay(1200);
      }

      if (isPausedRef.current) {
        setIsLoading(false);
        setProgressMsg("Debate paused. Click resume to continue.");
        return;
      }

      // Step 4: Attacker Counter
      if (!currentRound.counter) {
        setProgressMsg(`Round ${roundIdx + 1}: Attacker countering rebuttal...`);
        const res = await fetch('http://localhost:8000/api/debate/attacker/counter', {
          method: 'POST',
          headers: { 'Content-Type': 'application/json' },
          body: JSON.stringify({
            defender_claim: currentRound.defender,
            attacker_attack: currentRound.attacker,
            defender_rebuttal: currentRound.rebuttal
          })
        });
        if (!res.ok) throw new Error("Attacker counter failed.");
        const counterData = await res.json();
        currentRound.counter = counterData.counter;
        setRounds(prev => {
          const updated = [...prev];
          updated[roundIdx] = { ...currentRound };
          return updated;
        });

        appendMessage({
          id: `counter-${roundIdx}`,
          sender: 'attacker',
          name: 'Skeptical VC (Attacker Counter)',
          text: counterData.counter
        });

        await delay(1200);
      }

      if (isPausedRef.current) {
        setIsLoading(false);
        setProgressMsg("Debate paused. Click resume to continue.");
        return;
      }

      // Step 5: Optional Final Response & Evaluation
      if (!currentRound.evaluation) {
        setProgressMsg(`Round ${roundIdx + 1}: Evaluating exchange...`);

        // Check scores so far
        const initialEvalRes = await fetch('http://localhost:8000/api/debate/evaluate_round', {
          method: 'POST',
          headers: { 'Content-Type': 'application/json' },
          body: JSON.stringify({
            defender_claim: currentRound.defender,
            attacker_attack: currentRound.attacker,
            defender_rebuttal: currentRound.rebuttal,
            attacker_counter: currentRound.counter,
            defender_final_response: null
          })
        });
        if (!initialEvalRes.ok) throw new Error("Round evaluation failed.");
        let evaluation = await initialEvalRes.json();

        // If gap is tight (< 15%), Defender makes a final response to win the point
        let finalResponseText = "";
        if (evaluation.confidence_gap < 15) {
          setProgressMsg(`Round ${roundIdx + 1}: Close debate. Defender making final response...`);
          const finalRes = await fetch('http://localhost:8000/api/debate/defender/final_response', {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify({
              defender_claim: currentRound.defender,
              attacker_attack: currentRound.attacker,
              defender_rebuttal: currentRound.rebuttal,
              attacker_counter: currentRound.counter
            })
          });
          if (finalRes.ok) {
            const finalData = await finalRes.json();
            finalResponseText = finalData.final_response;
            currentRound.final_response = finalResponseText;

            appendMessage({
              id: `final-${roundIdx}`,
              sender: 'defender',
              name: `${blueprint.name || 'Founder'} (Final Response)`,
              text: finalResponseText
            });

            await delay(1200);

            // Re-evaluate round
            const finalEvalRes = await fetch('http://localhost:8000/api/debate/evaluate_round', {
              method: 'POST',
              headers: { 'Content-Type': 'application/json' },
              body: JSON.stringify({
                defender_claim: currentRound.defender,
                attacker_attack: currentRound.attacker,
                defender_rebuttal: currentRound.rebuttal,
                attacker_counter: currentRound.counter,
                defender_final_response: finalResponseText
              })
            });
            if (finalEvalRes.ok) {
              evaluation = await finalEvalRes.json();
            }
          }
        }

        currentRound.evaluation = evaluation;
        setRounds(prev => {
          const updated = [...prev];
          updated[roundIdx] = { ...currentRound };
          return updated;
        });

        appendMessage({
          id: `verdict-${roundIdx}`,
          sender: 'system',
          name: `Round ${roundIdx + 1} System Verdict: ${topic.topic}`,
          text: `Round Winner: ${evaluation.winner.toUpperCase()} | Confidence Gap: ${evaluation.confidence_gap}%`,
          score_badge: {
            defender: evaluation.defender_score,
            attacker: evaluation.attacker_score,
            winner: evaluation.winner
          }
        });
      }

      // Check for deadlock intervention (gap < 10%)
      const finalEvalObj = currentRound.evaluation;
      if (finalEvalObj.is_deadlock && !autoContinue) {
        setIsLoading(false);
        setProgressMsg(`Round ${roundIdx + 1} Deadlock: Human input requested.`);
        setWaitingForUserInput(true);
        setSelectedWinner("tie");
        setUserComment("");
      } else {
        setProgressMsg(`Round ${roundIdx + 1} finished. Auto-playing next topic...`);
        await delay(2500); // realistic gap
        runDebateRound(roundIdx + 1);
      }

    } catch (err) {
      setError(err.message || "An error occurred during the debate round.");
      setIsLoading(false);
    }
  };

  // User submits their verdict on a close round
  const handleSubmitUserDecision = () => {
    const roundIdx = currentRoundIndexRef.current;
    
    // Save user choice to the round history
    setRounds(prev => {
      const updated = [...prev];
      updated[roundIdx].user_decision = selectedWinner;
      updated[roundIdx].user_comment = userComment;
      return updated;
    });

    appendMessage({
      id: `user-decision-${roundIdx}`,
      sender: 'system',
      name: 'Incubator Director Vote',
      text: `Incubator Director voted: ${selectedWinner.toUpperCase()}.${userComment ? ` Comment: "${userComment}"` : ""}`
    });

    setWaitingForUserInput(false);
    
    // Continue to next round
    setTimeout(() => runDebateRound(roundIdx + 1), 100);
  };

  // Manual Pause / Resume
  const handleTogglePause = () => {
    if (isPaused) {
      setIsPaused(false);
      setProgressMsg("Resuming debate...");
      runDebateRound(currentRoundIndexRef.current);
    } else {
      setIsPaused(true);
      setProgressMsg("Debate paused. Click resume to continue.");
    }
  };

  // Stop debate early and generate judgment
  const handleStopAndJudge = async () => {
    setIsLoading(true);
    setWaitingForUserInput(false);
    setProgressMsg("Debate halted. Synthesizing final judgment with current history...");
    await generateFinalJudgment();
  };

  // Compile final Judge verdict
  const generateFinalJudgment = async () => {
    setIsLoading(true);
    try {
      const response = await fetch('http://localhost:8000/api/debate/judge', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({
          blueprint,
          rounds_history: roundsRef.current
        })
      });
      if (!response.ok) throw new Error("Judge failed to deliver verdict.");
      const data = await response.json();
      setVerdict(data);
      setProgressMsg("Analysis complete.");
    } catch (err) {
      setError(err.message || "Error generating judgment.");
    } finally {
      setIsLoading(false);
    }
  };

  // Update individual blueprint field
  const handleUpdateBlueprintField = (key, val) => {
    setBlueprint(prev => ({ ...prev, [key]: val }));
  };

  // Update blueprint key features
  const handleUpdateFeatures = (val) => {
    const arr = val.split(',').map(f => f.trim()).filter(f => f.length > 0);
    setBlueprint(prev => ({ ...prev, key_features: arr }));
  };

  // Adopt Pivot
  const handleAdoptPivot = () => {
    if (!verdict?.pivot_suggestion) return;
    setIdea(verdict.pivot_suggestion);
    setOverview(null);
    setBlueprint(null);
    setPrototype(null);
    setVerdict(null);
    setRounds([]);
    setMessages([]);
    setStep(1);
  };

  const handleStopDebate = () => {
    setStep(1);
    setIdea("");
    setOverview(null);
    setBlueprint(null);
    setPrototype(null);
    setVerdict(null);
    setRounds([]);
    setMessages([]);
  };

  const getVerdictBadgeClass = (v) => {
    if (!v) return "";
    const clean = v.toLowerCase();
    if (clean.includes("kill")) return "verdict-badge kill";
    if (clean.includes("conditional")) return "verdict-badge conditional-go";
    return "verdict-badge go";
  };

  const getStepStatus = (s) => {
    if (step > s) return "step-completed";
    if (Math.abs(step - s) < 0.1) return "step-active";
    return "step-upcoming";
  };

  const score = verdict?.viability_score || 0;
  const radius = 70;
  const circumference = 2 * Math.PI * radius;
  const strokeDashoffset = circumference - (score / 100) * circumference;

  return (
    <div className="app-container">
      {/* Timeline progress stepper */}
      <div className="stepper-container">
        <div className={`step-item ${getStepStatus(1)}`}>
          <div className="step-circle">1</div>
          <span>Pitch Idea</span>
        </div>
        <div className="step-line" />
        
        <div className={`step-item ${getStepStatus(1.5)}`}>
          <div className="step-circle">2</div>
          <span>Guided Discovery</span>
        </div>
        <div className="step-line" />

        <div className={`step-item ${getStepStatus(2)}`}>
          <div className="step-circle">3</div>
          <span>Refined Blueprint</span>
        </div>
        <div className="step-line" />

        <div className={`step-item ${getStepStatus(2.5)}`}>
          <div className="step-circle">4</div>
          <span>Red Team Overview</span>
        </div>
        <div className="step-line" />

        <div className={`step-item ${getStepStatus(3)}`}>
          <div className="step-circle">5</div>
          <span>Adversarial Debate</span>
        </div>
      </div>

      {error && (
        <div className="glass-card" style={{ 
          borderLeft: '4px solid #ef4444', marginBottom: '2rem', display: 'flex', alignItems: 'center', gap: '0.75rem',
          maxWidth: '850px', margin: '0 auto 2rem auto'
        }}>
          <AlertCircle style={{ color: '#ef4444' }} />
          <div>
            <h4 style={{ margin: '0 0 0.2rem 0', color: '#fca5a5' }}>Execution Error</h4>
            <p style={{ margin: 0, color: 'var(--text-secondary)', fontSize: '0.95rem' }}>{error}</p>
          </div>
        </div>
      )}

      {/* STEP 1: Pitch Idea */}
      {step === 1 && (
        <section className="input-section glass-card">
          <h2 style={{ margin: '0 0 1.5rem 0', display: 'flex', alignItems: 'center', gap: '0.5rem', fontSize: '1.8rem' }}>
            <Sparkles style={{ color: 'var(--accent-primary)' }} />
            Pitch Your Startup Idea
          </h2>
          <form onSubmit={handleStartDiscovery}>
            <textarea
              className="idea-textarea"
              placeholder="e.g., A mobile app where college students can rent out their textbooks, sell class notes, and book verified tutoring sessions with instant payouts."
              value={idea}
              onChange={(e) => setIdea(e.target.value)}
              required
              disabled={isLoading}
            />
            <button type="submit" className="btn-primary" disabled={isLoading || !idea.trim()}>
              {isLoading ? (
                <>
                  <RefreshCw className="spinner" />
                  Analyzing Details...
                </>
              ) : (
                <>
                  Start Startup Analysis
                  <ArrowRight size={18} />
                </>
              )}
            </button>
          </form>
        </section>
      )}

      {/* STEP 1.5: Guided Discovery Questions */}
      {step === 1.5 && (
        <section className="overview-section glass-card" style={{ maxWidth: '750px' }}>
          <h2 style={{ margin: '0 0 1rem 0', display: 'flex', alignItems: 'center', gap: '0.5rem', fontSize: '1.6rem' }}>
            <HelpCircle style={{ color: 'var(--accent-primary)' }} />
            Guided Idea Discovery
          </h2>
          <p style={{ color: 'var(--text-secondary)', marginBottom: '2rem', fontSize: '0.98rem' }}>
            Your idea is a great starting point, but we need a few more details to perform a robust red-team analysis. Please answer these questions to help build your Startup Blueprint:
          </p>

          <form onSubmit={handleSubmitAnswers} className="discovery-form">
            {questions.map((q, idx) => (
              <div key={q.id} className="discovery-question-group glass-card" style={{ background: 'rgba(0,0,0,0.15)', marginBottom: '1.5rem' }}>
                <label style={{ display: 'block', fontWeight: '600', marginBottom: '0.75rem', fontSize: '1.05rem', color: 'var(--text-primary)' }}>
                  {idx + 1}. {q.text}
                </label>
                
                {q.choices && q.choices.length > 0 ? (
                  <div className="discovery-choices">
                    {q.choices.map((choice) => (
                      <button
                        key={choice}
                        type="button"
                        className={`choice-btn ${answers[q.id] === choice ? 'selected' : ''}`}
                        onClick={() => setAnswers(prev => ({ ...prev, [q.id]: choice }))}
                      >
                        {choice}
                      </button>
                    ))}
                    <input 
                      type="text" 
                      placeholder="Other..." 
                      className="discovery-input"
                      style={{ marginTop: '0.5rem', width: '100%' }}
                      value={q.choices.includes(answers[q.id]) ? "" : answers[q.id]}
                      onChange={(e) => setAnswers(prev => ({ ...prev, [q.id]: e.target.value }))}
                    />
                  </div>
                ) : (
                  <input
                    type="text"
                    className="discovery-input"
                    placeholder="Type your answer here..."
                    required
                    value={answers[q.id] || ""}
                    onChange={(e) => setAnswers(prev => ({ ...prev, [q.id]: e.target.value }))}
                  />
                )}
              </div>
            ))}

            <div className="overview-actions">
              <button type="button" className="btn-secondary" onClick={() => setStep(1)} disabled={isLoading}>
                Back
              </button>
              <button type="submit" className="btn-primary" disabled={isLoading}>
                {isLoading ? (
                  <>
                    <RefreshCw className="spinner" />
                    Assembling Blueprint...
                  </>
                ) : (
                  <>
                    Build Blueprint & Prototype
                    <ArrowRight size={18} />
                  </>
                )}
              </button>
            </div>
          </form>
        </section>
      )}

      {/* STEP 2: Blueprint & Prototype Review Screen */}
      {step === 2 && blueprint && (
        <section className="blueprint-preview-section" style={{ animation: 'fadeIn 0.5s ease-out' }}>
          <div style={{ textAlign: 'center', marginBottom: '2.5rem' }}>
            <h2 style={{ fontSize: '2rem', fontWeight: 800, margin: '0 0 0.5rem 0', display: 'flex', justifyItems: 'center', justifyContent: 'center', gap: '0.5rem' }}>
              <Layers style={{ color: 'var(--accent-primary)' }} />
              Refined Startup Blueprint & Concept Prototype
            </h2>
            <p style={{ color: 'var(--text-secondary)', margin: 0 }}>
              We have structured your idea into a standardized business blueprint and conceptual layout. You can edit the blueprint directly.
            </p>
          </div>

          <div className="blueprint-grid" style={{ display: 'grid', gridTemplateColumns: '1fr', gap: '2rem', marginBottom: '3rem' }}>
            {/* COLUMN 1: Blueprint Card (Editable) */}
            <div className="glass-card blueprint-card" style={{ borderTop: '4px solid var(--accent-primary)' }}>
              <h3 style={{ margin: '0 0 1.5rem 0', display: 'flex', alignItems: 'center', gap: '0.5rem', color: '#a5b4fc', fontSize: '1.4rem' }}>
                <FileText size={20} />
                Startup Business Blueprint
              </h3>
              
              <div className="blueprint-fields">
                <div className="field-group">
                  <label>Suggested Startup Name</label>
                  <input 
                    type="text" 
                    value={blueprint.name || ""} 
                    onChange={(e) => handleUpdateBlueprintField("name", e.target.value)}
                  />
                </div>

                <div className="field-grid-2">
                  <div className="field-group">
                    <label>Industry</label>
                    <input 
                      type="text" 
                      value={blueprint.industry || ""} 
                      onChange={(e) => handleUpdateBlueprintField("industry", e.target.value)}
                    />
                  </div>
                  <div className="field-group">
                    <label>Product Platform</label>
                    <input 
                      type="text" 
                      value={blueprint.product_type || ""} 
                      onChange={(e) => handleUpdateBlueprintField("product_type", e.target.value)}
                    />
                  </div>
                </div>

                <div className="field-group">
                  <label>Target Audience</label>
                  <input 
                    type="text" 
                    value={blueprint.target_audience || ""} 
                    onChange={(e) => handleUpdateBlueprintField("target_audience", e.target.value)}
                  />
                </div>

                <div className="field-group">
                  <label>Core Problem Statement</label>
                  <textarea 
                    value={blueprint.problem || ""} 
                    onChange={(e) => handleUpdateBlueprintField("problem", e.target.value)}
                  />
                </div>

                <div className="field-group">
                  <label>Proposed Solution</label>
                  <textarea 
                    value={blueprint.solution || ""} 
                    onChange={(e) => handleUpdateBlueprintField("solution", e.target.value)}
                  />
                </div>

                <div className="field-group">
                  <label>Revenue Model</label>
                  <input 
                    type="text" 
                    value={blueprint.revenue_model || ""} 
                    onChange={(e) => handleUpdateBlueprintField("revenue_model", e.target.value)}
                  />
                </div>

                <div className="field-group">
                  <label>Key Features (comma separated)</label>
                  <input 
                    type="text" 
                    value={blueprint.key_features?.join(', ') || ""} 
                    onChange={(e) => handleUpdateFeatures(e.target.value)}
                  />
                </div>

                <div className="field-group">
                  <label>Unique Value Proposition (UVP)</label>
                  <textarea 
                    value={blueprint.unique_value_proposition || ""} 
                    onChange={(e) => handleUpdateBlueprintField("unique_value_proposition", e.target.value)}
                  />
                </div>
              </div>
            </div>

            {/* COLUMN 2: Concept Prototype Preview */}
            {prototype && (
              <div className="glass-card prototype-card" style={{ borderTop: '4px solid var(--defender-color)', background: 'rgba(17, 24, 39, 0.5)' }}>
                <h3 style={{ margin: '0 0 1.5rem 0', display: 'flex', alignItems: 'center', gap: '0.5rem', color: '#6ee7b7', fontSize: '1.4rem' }}>
                  <Eye size={20} />
                  Conceptual Product Prototype
                </h3>

                <div className="prototype-details" style={{ display: 'flex', flexDirection: 'column', gap: '1.5rem' }}>
                  <div>
                    <h5 className="proto-subheading">Product Concept Summary</h5>
                    <p className="proto-text">{prototype.product_summary}</p>
                  </div>

                  <div>
                    <h5 className="proto-subheading">Primary Screens / Views</h5>
                    <div style={{ display: 'flex', flexDirection: 'column', gap: '0.5rem', marginTop: '0.5rem' }}>
                      {prototype.primary_screens?.map((screen, sIdx) => (
                        <div key={sIdx} className="proto-item-badge">
                          <span className="proto-number">{sIdx+1}</span>
                          <span>{screen}</span>
                        </div>
                      ))}
                    </div>
                  </div>

                  <div>
                    <h5 className="proto-subheading">Core User Journey</h5>
                    <p className="proto-text" style={{ fontStyle: 'italic', background: 'rgba(0,0,0,0.2)', padding: '0.75rem', borderRadius: '0.5rem' }}>
                      "{prototype.user_journey}"
                    </p>
                  </div>

                  <div>
                    <h5 className="proto-subheading">Key Backend Workflows</h5>
                    <ul className="proto-list">
                      {prototype.key_workflows?.map((w, wIdx) => (
                        <li key={wIdx}>{w}</li>
                      ))}
                    </ul>
                  </div>

                  <div>
                    <h5 className="proto-subheading">Minimum Viable Product (MVP) Feature List</h5>
                    <div className="queries-container" style={{ gap: '0.4rem', marginTop: '0.5rem' }}>
                      {prototype.mvp_features?.map((f, fIdx) => (
                        <span key={fIdx} className="query-tag" style={{ border: '1px solid rgba(16, 185, 129, 0.3)', background: 'rgba(16, 185, 129, 0.05)', color: '#a7f3d0' }}>
                          <Check size={12} />
                          {f}
                        </span>
                      ))}
                    </div>
                  </div>
                </div>
              </div>
            )}
          </div>

          <div className="overview-actions" style={{ maxWidth: '600px', margin: '0 auto' }}>
            <button className="btn-secondary" onClick={() => setStep(1)} disabled={isLoading}>
              Reset Idea
            </button>
            <button className="btn-primary" onClick={handleGetOverview} disabled={isLoading}>
              {isLoading ? (
                <>
                  <RefreshCw className="spinner" />
                  Compiling Red Team Overview...
                </>
              ) : (
                <>
                  Approve Blueprint & Continue
                  <ArrowRight size={18} />
                </>
              )}
            </button>
          </div>
        </section>
      )}

      {/* STEP 2.5: Overview Gate */}
      {step === 2.5 && overview && (
        <section className="overview-section glass-card">
          <div className="overview-title">
            <Sparkles style={{ color: 'var(--accent-primary)' }} />
            Red Team Initial Overview
          </div>
          <p style={{ color: 'var(--text-secondary)', marginBottom: '2rem' }}>
            Here is the initial market overview and major battle topics generated from your refined blueprint. Approve to run the full adversarial debate.
          </p>

          <div className="overview-grid">
            <div className="glass-card overview-market-card">
              <h4 style={{ margin: '0 0 0.5rem 0', display: 'flex', alignItems: 'center', gap: '0.4rem', color: 'var(--judge-color)' }}>
                <BookOpen size={18} />
                Initial Market Context
              </h4>
              <p style={{ margin: 0, color: 'var(--text-secondary)', fontSize: '0.98rem' }}>{overview.market_context}</p>
            </div>

            <div className="glass-card overview-assumptions-card">
              <h4 style={{ margin: '0 0 0.75rem 0', display: 'flex', alignItems: 'center', gap: '0.4rem', color: 'var(--attacker-color)' }}>
                <HelpCircle size={18} />
                Battle Topics to Stress-Test
              </h4>
              <ul className="assumptions-list" style={{ listStyle: 'none', paddingLeft: 0 }}>
                {overview.battle_topics?.map((topic, i) => (
                  <li key={i} style={{ marginBottom: '1rem', borderBottom: '1px solid rgba(255,255,255,0.03)', paddingBottom: '0.5rem' }}>
                    <strong style={{ color: 'var(--text-primary)', display: 'block', marginBottom: '0.15rem' }}>
                      {i + 1}. {topic.topic}
                    </strong>
                    <span style={{ color: 'var(--text-secondary)', fontSize: '0.92rem' }}>{topic.description}</span>
                  </li>
                ))}
              </ul>
            </div>
          </div>

          <div className="overview-actions">
            <button className="btn-secondary" onClick={() => setStep(2)} disabled={isLoading}>
              Back to Blueprint
            </button>
            <button className="btn-primary" onClick={handleStartDebate} disabled={isLoading}>
              Launch Adversarial Debate
              <ArrowRight size={18} />
            </button>
          </div>
        </section>
      )}

      {/* STEP 3: Debate Arena */}
      {step === 3 && (
        <div style={{ animation: 'fadeIn 0.5s ease-out' }}>
          
          {/* Debate Interactive Sticky Control Bar */}
          <div className="glass-card control-bar" style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', padding: '1rem 1.5rem', marginBottom: '2rem', border: '1px solid rgba(255, 255, 255, 0.08)' }}>
            <div style={{ display: 'flex', alignItems: 'center', gap: '1rem' }}>
              <span className="pulse" style={{ fontSize: '0.95rem', fontWeight: 600, color: 'var(--text-secondary)' }}>
                {progressMsg}
              </span>
            </div>

            <div style={{ display: 'flex', alignItems: 'center', gap: '0.75rem' }}>
              {/* Auto Continue toggle */}
              <label style={{ display: 'flex', alignItems: 'center', gap: '0.35rem', fontSize: '0.85rem', cursor: 'pointer', marginRight: '0.5rem', color: 'var(--text-secondary)' }}>
                <input 
                  type="checkbox" 
                  checked={autoContinue} 
                  onChange={(e) => setAutoContinue(e.target.checked)} 
                />
                Force Auto-Continue
              </label>

              {/* Pause/Resume */}
              {!verdict && !waitingForUserInput && (
                <button className="btn-secondary" style={{ padding: '0.5rem 1rem', fontSize: '0.9rem', gap: '0.35rem' }} onClick={handleTogglePause}>
                  {isPaused ? <Play size={14} /> : <Pause size={14} />}
                  {isPaused ? "Resume Debate" : "Pause Debate"}
                </button>
              )}

              {/* Skip to final verdict */}
              {!verdict && (
                <button className="btn-primary" style={{ padding: '0.5rem 1rem', fontSize: '0.9rem', gap: '0.35rem', background: 'linear-gradient(135deg, #f59e0b 0%, #d97706 100%)', border: 'none', boxShadow: 'none' }} onClick={handleStopAndJudge}>
                  <Scale size={14} />
                  Skip To Final Verdict
                </button>
              )}

              {/* Edit Blueprint */}
              {!verdict && (
                <button className="btn-secondary" style={{ padding: '0.5rem 1rem', fontSize: '0.9rem', gap: '0.35rem' }} onClick={() => setStep(2)}>
                  <Layers size={14} />
                  Edit Blueprint
                </button>
              )}

              {/* Stop Debate */}
              {!verdict && (
                <button className="btn-secondary" style={{ padding: '0.5rem 1rem', fontSize: '0.9rem', gap: '0.35rem', borderColor: 'rgba(239, 68, 68, 0.4)', color: '#fca5a5' }} onClick={handleStopDebate}>
                  <AlertCircle size={14} style={{ color: '#ef4444' }} />
                  Stop Debate
                </button>
              )}
            </div>
          </div>

          {/* Interactive Guided Human Gate (Ambiguous Rounds Pause) */}
          {waitingForUserInput && (
            <div className="glass-card user-decision-box" style={{ border: '2px solid var(--accent-primary)', background: 'rgba(99, 102, 241, 0.08)', padding: '2rem', marginBottom: '2.5rem', animation: 'scaleUp 0.4s ease-out' }}>
              <h3 style={{ margin: '0 0 0.5rem 0', color: '#a5b4fc', display: 'flex', alignItems: 'center', gap: '0.5rem', fontSize: '1.4rem' }}>
                <Scale size={20} />
                Debate is Deadlocked! Who do you agree with?
              </h3>
              <p style={{ color: 'var(--text-secondary)', margin: '0 0 1.5rem 0', fontSize: '0.95rem' }}>
                Both agents are equally strong on this topic. As the incubator director, who do you think won this point?
              </p>

              <div style={{ display: 'flex', flexWrap: 'wrap', gap: '0.75rem', marginBottom: '1.5rem' }}>
                <button 
                  className={`choice-btn ${selectedWinner === 'defender' ? 'selected' : ''}`}
                  style={{ flexGrow: 1 }}
                  onClick={() => setSelectedWinner("defender")}
                >
                  🟢 Defender is Stronger
                </button>
                <button 
                  className={`choice-btn ${selectedWinner === 'attacker' ? 'selected' : ''}`}
                  style={{ flexGrow: 1 }}
                  onClick={() => setSelectedWinner("attacker")}
                >
                  🔴 Attacker is Stronger
                </button>
                <button 
                  className={`choice-btn ${selectedWinner === 'tie' ? 'selected' : ''}`}
                  style={{ flexGrow: 1 }}
                  onClick={() => setSelectedWinner("tie")}
                >
                  ⚖️ Too Close / Tie
                </button>
              </div>

              <div style={{ marginBottom: '1.5rem' }}>
                <label style={{ display: 'block', fontSize: '0.85rem', fontWeight: 600, marginBottom: '0.5rem', color: 'var(--text-secondary)' }}>
                  Add Your Opinion / Comments (Optional)
                </label>
                <textarea 
                  className="discovery-input"
                  style={{ minHeight: '60px', resize: 'vertical' }}
                  placeholder="e.g., The defender is right about low CAC because student clubs provide a direct route, but the attacker's concern about transaction scale is valid."
                  value={userComment}
                  onChange={(e) => setUserComment(e.target.value)}
                />
              </div>

              <div style={{ display: 'flex', justifyContent: 'flex-end', gap: '0.75rem' }}>
                <button className="btn-secondary" style={{ padding: '0.6rem 1.2rem', fontSize: '0.95rem' }} onClick={handleStopAndJudge}>
                  End Debate & Judge Now
                </button>
                <button className="btn-primary" style={{ padding: '0.6rem 1.5rem', fontSize: '0.95rem', width: 'auto' }} onClick={handleSubmitUserDecision}>
                  Submit & Continue
                  <ArrowRight size={16} />
                </button>
              </div>
            </div>
          )}

          {/* Chronological Debate Messaging Thread */}
          <div className="debate-thread-container" style={{ display: 'flex', flexDirection: 'column', gap: '1.5rem', marginBottom: '3rem' }}>
            {messages.map((msg, mIdx) => {
              if (msg.sender === 'system') {
                return (
                  <div key={msg.id || mIdx} className="glass-card system-message-card" style={{ borderLeft: '4px solid var(--judge-color)', background: 'rgba(245, 158, 11, 0.03)', padding: '1.25rem 1.5rem', borderRadius: '12px', width: '100%', boxSizing: 'border-box' }}>
                    <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', marginBottom: '0.5rem' }}>
                      <span style={{ display: 'flex', alignItems: 'center', gap: '0.4rem', fontWeight: 700, color: 'var(--judge-color)', fontSize: '0.9rem', textTransform: 'uppercase' }}>
                        <Scale size={16} />
                        {msg.name}
                      </span>
                      {msg.score_badge && (
                        <div style={{ display: 'flex', gap: '0.5rem', alignItems: 'center' }}>
                          <span className="score-badge defender">DEF: {msg.score_badge.defender}</span>
                          <span style={{ color: 'var(--text-muted)', fontSize: '0.8rem' }}>vs</span>
                          <span className="score-badge attacker">ATT: {msg.score_badge.attacker}</span>
                        </div>
                      )}
                    </div>
                    <p style={{ margin: 0, color: 'var(--text-primary)', fontSize: '0.98rem', fontWeight: 600 }}>{msg.text}</p>
                  </div>
                );
              }
              
              const isDefender = msg.sender === 'defender';
              return (
                <div 
                  key={msg.id || mIdx} 
                  className={`chat-bubble ${isDefender ? 'defender' : 'attacker'}`}
                  style={{
                    display: 'flex',
                    flexDirection: 'column',
                    gap: '0.5rem',
                    background: isDefender ? 'rgba(16, 185, 129, 0.03)' : 'rgba(244, 63, 94, 0.03)',
                    border: isDefender ? '1px solid rgba(16, 185, 129, 0.12)' : '1px solid rgba(244, 63, 94, 0.12)',
                    borderLeft: isDefender ? '4px solid var(--defender-color)' : '4px solid var(--attacker-color)',
                    borderRadius: '12px',
                    padding: '1.5rem',
                    alignSelf: isDefender ? 'flex-start' : 'flex-end',
                    width: '100%',
                    boxSizing: 'border-box',
                    boxShadow: '0 4px 15px rgba(0,0,0,0.15)',
                    animation: 'slideInUp 0.4s ease-out'
                  }}
                >
                  <div style={{ display: 'flex', alignItems: 'center', gap: '0.5rem', borderBottom: '1px solid rgba(255,255,255,0.04)', paddingBottom: '0.5rem', marginBottom: '0.25rem' }}>
                    {isDefender ? <Shield size={16} style={{ color: 'var(--defender-color)' }} /> : <Flame size={16} style={{ color: 'var(--attacker-color)' }} />}
                    <span style={{ fontWeight: 700, color: isDefender ? 'var(--defender-color)' : 'var(--attacker-color)', fontSize: '0.9rem', textTransform: 'uppercase' }}>
                      {msg.name}
                    </span>
                  </div>
                  {msg.title && <h4 style={{ margin: '0 0 0.25rem 0', fontSize: '1.1rem', fontWeight: 700, color: 'var(--text-primary)' }}>{msg.title}</h4>}
                  <p style={{ margin: 0, color: 'var(--text-secondary)', fontSize: '1rem', lineHeight: 1.5 }}>
                    {msg.text}
                  </p>
                  {msg.citations?.length > 0 && (
                    <div className="citations" style={{ marginTop: '0.75rem' }}>
                      {msg.citations.map((cit, cIdx) => (
                        <a href={cit} key={cIdx} target="_blank" rel="noopener noreferrer" className="citation-link">
                          Source {cIdx + 1}
                          <ArrowUpRight size={10} />
                        </a>
                      ))}
                    </div>
                  )}
                </div>
              );
            })}
          </div>

          {/* FINAL VERDICT SECTION */}
          {verdict && (
            <section className="glass-card judge-section">
              <div style={{ 
                display: 'flex', alignItems: 'center', gap: '0.5rem', fontSize: '1.6rem', fontWeight: 800,
                color: 'var(--judge-color)', borderBottom: '1px solid rgba(255, 255, 255, 0.05)',
                paddingBottom: '1rem', marginBottom: '2rem'
              }}>
                <Scale size={24} />
                Adversarial Verdict & Incubator Director Assessment
              </div>

              <div className="judge-grid">
                {/* Visual Gauge */}
                <div className="gauge-wrapper">
                  <svg className="gauge-svg">
                    <defs>
                      <linearGradient id="scoreGradient" x1="0%" y1="0%" x2="100%" y2="100%">
                        <stop offset="0%" stopColor="#f59e0b" />
                        <stop offset="50%" stopColor="#10b981" />
                        <stop offset="100%" stopColor="#6366f1" />
                      </linearGradient>
                    </defs>
                    <circle cx="90" cy="90" r={radius} className="gauge-bg" />
                    <circle 
                      cx="90" 
                      cy="90" 
                      r={radius} 
                      className="gauge-fill" 
                      strokeDasharray={circumference}
                      strokeDashoffset={strokeDashoffset}
                    />
                    <text x="90" y="90" className="gauge-text">{score}</text>
                  </svg>
                  
                  <span style={{ fontSize: '0.85rem', color: 'var(--text-muted)', marginTop: '0.5rem', fontWeight: 600 }}>
                    Viability Score
                  </span>
                  
                  <span className={getVerdictBadgeClass(verdict.verdict)}>
                    {verdict.verdict}
                  </span>
                </div>

                {/* Judge Commentary */}
                <div className="judge-content">
                  <p className="insight-box">"{verdict.key_insight}"</p>
                  <p className="rationale-text">{verdict.verdict_rationale}</p>
                  
                  {verdict.pivot_suggestion && (
                    <div className="pivot-container">
                      <h5>
                        <RefreshCw size={16} />
                        Incubator Pivot Roadmap
                      </h5>
                      <p className="pivot-text">{verdict.pivot_suggestion}</p>
                      
                      <div className="pivot-actions">
                        <button className="btn-pivot-rerun" onClick={handleAdoptPivot}>
                          Adopt Pivot & Rerun Debate
                          <ArrowRight size={16} />
                        </button>
                      </div>
                    </div>
                  )}
                </div>
              </div>
            </section>
          )}

          {!isLoading && verdict && (
            <div style={{ display: 'flex', justifyContent: 'center', marginTop: '3rem', gap: '1rem' }}>
              <button className="btn-secondary" style={{ padding: '0.75rem 1.5rem', fontSize: '0.95rem' }} onClick={() => setStep(1)}>
                Test Another Idea
              </button>
            </div>
          )}

          <div ref={debateBottomRef} style={{ height: '50px' }} />
        </div>
      )}
    </div>
  );
}
