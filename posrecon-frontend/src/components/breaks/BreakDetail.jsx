import { useState } from "react";
import { useQuery, useMutation, useQueryClient } from "@tanstack/react-query";
import { updateBreak, escalateBreak, addComment, getComments, getClipUrl, extractClip } from "../../api/client.js";
import StatusBadge from "../layout/StatusBadge.jsx";
import ClipPlayer from "../video/ClipPlayer.jsx";
import { format } from "date-fns";

const ACCENT = "#00C896";
const BTN = (color, bg) => ({
  padding:"7px 14px", borderRadius:6, border:`1px solid ${color}`,
  background: bg || "transparent", color, fontSize:12, fontWeight:600,
  cursor:"pointer", transition:"all 0.15s",
});

export default function BreakDetail({ brk, onClose }) {
  const qc = useQueryClient();
  const [comment, setComment] = useState("");
  const [author, setAuthor] = useState("Investigator");
  const [showClip, setShowClip] = useState(false);

  const { data: comments = [] } = useQuery({
    queryKey: ["comments", brk.id],
    queryFn: () => getComments(brk.id),
  });

  const { data: clipData, refetch: refetchClip } = useQuery({
    queryKey: ["clip", brk.id],
    queryFn: () => getClipUrl(brk.id),
    enabled: false,
  });

  const updateMut = useMutation({
    mutationFn: (d) => updateBreak(brk.id, d),
    onSuccess: () => qc.invalidateQueries(["breaks"]),
  });

  const escalateMut = useMutation({
    mutationFn: () => escalateBreak(brk.id),
    onSuccess: () => qc.invalidateQueries(["breaks"]),
  });

  const commentMut = useMutation({
    mutationFn: () => addComment(brk.id, { author, comment }),
    onSuccess: () => { qc.invalidateQueries(["comments", brk.id]); setComment(""); },
  });

  const extractMut = useMutation({
    mutationFn: () => extractClip(brk.id),
    onSuccess: () => setTimeout(() => refetchClip(), 3000),
  });

  const handleLoadClip = async () => {
    setShowClip(true);
    await refetchClip();
  };

  const inp = {
    width:"100%", background:"#060d1a", border:"1px solid #1a2640",
    borderRadius:6, padding:"8px 12px", color:"#c0d0e8", fontSize:12,
    outline:"none",
  };

  return (
    <div style={{
      background:"#080f1e", border:"1px solid #1a2640", borderRadius:10,
      padding:20, height:"100%", overflowY:"auto",
    }}>
      <div style={{ display:"flex", justifyContent:"space-between", alignItems:"center", marginBottom:16 }}>
        <div style={{ fontFamily:"'IBM Plex Mono',monospace", fontSize:13, color:ACCENT }}>
          {brk.break_ref}
        </div>
        <button onClick={onClose} style={{ background:"none", border:"none", color:"#4a6080",
                                           fontSize:18, cursor:"pointer" }}>×</button>
      </div>

      {/* Badges */}
      <div style={{ display:"flex", gap:8, flexWrap:"wrap", marginBottom:16 }}>
        <StatusBadge label={brk.severity} size="md" />
        <StatusBadge label={brk.status?.replace("_"," ")} size="md" />
        <span style={{ fontSize:11, color:"#4a6080", textTransform:"uppercase",
                       letterSpacing:"0.08em", padding:"3px 0" }}>
          {brk.break_type?.replace(/_/g," ")}
        </span>
      </div>

      {/* Key info */}
      <div style={{ display:"grid", gridTemplateColumns:"1fr 1fr", gap:8, marginBottom:16 }}>
        {[
          ["Amount",    brk.amount ? `${parseFloat(brk.amount).toLocaleString()} ${brk.currency}` : "—"],
          ["Cashier",   brk.cashier_ref || "—"],
          ["Terminal",  brk.terminal_ref || "—"],
          ["Time",      brk.event_timestamp ? format(new Date(brk.event_timestamp), "dd MMM HH:mm:ss") : "—"],
        ].map(([k, v]) => (
          <div key={k} style={{ background:"#060d1a", borderRadius:6, padding:"8px 12px" }}>
            <div style={{ fontSize:10, color:"#3a5070", textTransform:"uppercase",
                          letterSpacing:"0.08em", marginBottom:3 }}>{k}</div>
            <div style={{ fontSize:13, fontWeight:600, color:"#c0d0e8",
                          fontFamily:"'IBM Plex Mono',monospace" }}>{v}</div>
          </div>
        ))}
      </div>

      {/* Description */}
      {brk.description && (
        <div style={{ background:"#060d1a", borderRadius:6, padding:"10px 12px", marginBottom:12,
                      fontSize:12, color:"#6a8090", lineHeight:1.6 }}>
          {brk.description}
        </div>
      )}

      {/* Root cause */}
      {brk.root_cause && (
        <div style={{ background:"#060d1a", borderRadius:6, padding:"10px 12px",
                      borderLeft:`2px solid ${ACCENT}`, marginBottom:12 }}>
          <div style={{ fontSize:10, color:ACCENT, textTransform:"uppercase",
                        letterSpacing:"0.08em", marginBottom:4 }}>Root Cause</div>
          <div style={{ fontSize:12, color:"#8aa0b0", lineHeight:1.6 }}>{brk.root_cause}</div>
        </div>
      )}

      {/* Recommended action */}
      {brk.recommended_action && (
        <div style={{ background:"#060d1a", borderRadius:6, padding:"10px 12px",
                      borderLeft:"2px solid #D4840A", marginBottom:16 }}>
          <div style={{ fontSize:10, color:"#D4840A", textTransform:"uppercase",
                        letterSpacing:"0.08em", marginBottom:4 }}>Recommended Action</div>
          <div style={{ fontSize:12, color:"#8aa0b0", lineHeight:1.6 }}>{brk.recommended_action}</div>
        </div>
      )}

      {/* Video evidence */}
      <div style={{ marginBottom:16 }}>
        <div style={{ fontSize:11, color:"#3a5070", textTransform:"uppercase",
                      letterSpacing:"0.08em", marginBottom:8 }}>Video Evidence</div>
        {brk.video_clip_id ? (
          <div>
            {!showClip ? (
              <button onClick={handleLoadClip} style={BTN(ACCENT)}>
                ▶ Load Video Clip
              </button>
            ) : clipData?.presigned_url ? (
              <ClipPlayer url={clipData.presigned_url} />
            ) : (
              <div style={{ fontSize:12, color:"#4a6080" }}>Loading clip…</div>
            )}
          </div>
        ) : (
          <div style={{ display:"flex", gap:8, alignItems:"center" }}>
            <div style={{ fontSize:12, color:"#3a5070" }}>No clip attached.</div>
            <button onClick={() => extractMut.mutate()} style={BTN("#4a6080")}
                    disabled={extractMut.isPending}>
              {extractMut.isPending ? "Extracting…" : "Extract Clip"}
            </button>
          </div>
        )}
      </div>

      {/* Actions */}
      <div style={{ display:"flex", gap:8, flexWrap:"wrap", marginBottom:16,
                    paddingBottom:16, borderBottom:"1px solid #1a2640" }}>
        <button onClick={() => updateMut.mutate({ status:"in_review" })} style={BTN("#D4840A")}>
          Mark In Review
        </button>
        <button onClick={() => updateMut.mutate({ status:"resolved" })} style={BTN(ACCENT)}>
          Resolve
        </button>
        <button onClick={() => escalateMut.mutate()} style={BTN("#C0392B")}>
          Escalate
        </button>
        <button onClick={() => updateMut.mutate({ status:"waived" })} style={BTN("#4a6080")}>
          Waive
        </button>
      </div>

      {/* Comments */}
      <div style={{ marginBottom:12 }}>
        <div style={{ fontSize:11, color:"#3a5070", textTransform:"uppercase",
                      letterSpacing:"0.08em", marginBottom:10 }}>Comments ({comments.length})</div>
        {comments.map(c => (
          <div key={c.id} style={{ marginBottom:8, background:"#060d1a",
                                    borderRadius:6, padding:"8px 12px" }}>
            <div style={{ fontSize:10, color:"#3a5070", marginBottom:3 }}>
              {c.author} · {format(new Date(c.created_at), "dd MMM HH:mm")}
            </div>
            <div style={{ fontSize:12, color:"#8aa0b0" }}>{c.comment}</div>
          </div>
        ))}
      </div>

      {/* Add comment */}
      <div style={{ display:"flex", flexDirection:"column", gap:8 }}>
        <input value={author} onChange={e => setAuthor(e.target.value)}
               placeholder="Your name" style={{ ...inp, marginBottom:0 }} />
        <textarea value={comment} onChange={e => setComment(e.target.value)}
                  placeholder="Add investigation note…" rows={3}
                  style={{ ...inp, resize:"vertical", lineHeight:1.5 }} />
        <button onClick={() => commentMut.mutate()} disabled={!comment.trim() || commentMut.isPending}
                style={{ ...BTN(ACCENT, "#001a12"), alignSelf:"flex-end" }}>
          {commentMut.isPending ? "Saving…" : "Add Comment"}
        </button>
      </div>
    </div>
  );
}
