import { useState } from "react";
import { useQuery } from "@tanstack/react-query";
import { getBreaks, getClipUrl } from "../api/client.js";
import ClipPlayer from "../components/video/ClipPlayer.jsx";
import StatusBadge from "../components/layout/StatusBadge.jsx";
import { format } from "date-fns";

const ACCENT = "#00C896";

export default function VideoEvidence() {
  const [selBreak, setSelBreak] = useState(null);

  const { data: breaks = [], isLoading } = useQuery({
    queryKey: ["breaks-video"],
    queryFn: () => getBreaks({ limit: 50 }),
  });

  const withClips = breaks.filter(b => b.video_clip_id);
  const withoutClips = breaks.filter(b => !b.video_clip_id && b.status === "open");

  const { data: clipData } = useQuery({
    queryKey: ["clip-url", selBreak?.id],
    queryFn: () => getClipUrl(selBreak.id),
    enabled: !!selBreak?.video_clip_id,
  });

  return (
    <div style={{ display:"grid", gridTemplateColumns:"300px 1fr", gap:20, height:"calc(100vh - 120px)" }}>
      {/* Break list */}
      <div style={{ background:"#0a1424", border:"1px solid #1a2640", borderRadius:10,
                    overflowY:"auto" }}>
        <div style={{ padding:"14px 16px", borderBottom:"1px solid #1a2640",
                      fontSize:12, fontWeight:700, color:"#6a8090",
                      textTransform:"uppercase", letterSpacing:"0.1em" }}>
          Breaks with Evidence ({withClips.length})
        </div>
        {isLoading ? (
          <div style={{ padding:20, color:"#3a5070", fontSize:12 }}>Loading…</div>
        ) : withClips.length === 0 ? (
          <div style={{ padding:20, color:"#2a3a50", fontSize:12 }}>No clips attached yet.</div>
        ) : withClips.map(b => (
          <div key={b.id}
               onClick={() => setSelBreak(b)}
               style={{
                 padding:"12px 16px",
                 borderBottom:"1px solid #0d1828",
                 cursor:"pointer",
                 background: selBreak?.id === b.id ? "#0d1e30" : "transparent",
                 borderLeft: selBreak?.id === b.id ? `2px solid ${ACCENT}` : "2px solid transparent",
                 transition:"all 0.1s",
               }}>
            <div style={{ display:"flex", justifyContent:"space-between", marginBottom:4 }}>
              <span style={{ fontSize:11, fontFamily:"'IBM Plex Mono',monospace", color:ACCENT }}>
                {b.break_ref}
              </span>
              <StatusBadge label={b.severity} />
            </div>
            <div style={{ fontSize:11, color:"#4a6070",
                          textTransform:"uppercase", letterSpacing:"0.05em" }}>
              {b.break_type?.replace(/_/g," ")}
            </div>
            {b.event_timestamp && (
              <div style={{ fontSize:10, color:"#2a3a50", marginTop:3 }}>
                {format(new Date(b.event_timestamp), "dd MMM HH:mm:ss")}
              </div>
            )}
          </div>
        ))}

        {withoutClips.length > 0 && (
          <>
            <div style={{ padding:"10px 16px", fontSize:11, color:"#3a5070",
                          textTransform:"uppercase", letterSpacing:"0.08em",
                          background:"#060d1a", borderTop:"1px solid #1a2640" }}>
              Pending extraction ({withoutClips.length})
            </div>
            {withoutClips.map(b => (
              <div key={b.id} style={{ padding:"10px 16px", borderBottom:"1px solid #0d1828",
                                       opacity:0.5 }}>
                <div style={{ fontSize:11, fontFamily:"'IBM Plex Mono',monospace", color:"#4a6080" }}>
                  {b.break_ref}
                </div>
              </div>
            ))}
          </>
        )}
      </div>

      {/* Clip player */}
      <div style={{ background:"#0a1424", border:"1px solid #1a2640", borderRadius:10,
                    padding:20, display:"flex", flexDirection:"column", gap:16 }}>
        {!selBreak ? (
          <div style={{ flex:1, display:"flex", alignItems:"center", justifyContent:"center",
                        color:"#2a3a50", fontSize:14 }}>
            Select a break to view evidence clip.
          </div>
        ) : (
          <>
            <div>
              <div style={{ fontFamily:"'IBM Plex Mono',monospace", fontSize:14,
                            color:ACCENT, marginBottom:8 }}>{selBreak.break_ref}</div>
              <div style={{ display:"flex", gap:8, flexWrap:"wrap" }}>
                <StatusBadge label={selBreak.severity} size="md" />
                <StatusBadge label={selBreak.status?.replace("_"," ")} size="md" />
                <span style={{ fontSize:11, color:"#4a6080", padding:"3px 0",
                               textTransform:"uppercase" }}>
                  {selBreak.break_type?.replace(/_/g," ")}
                </span>
              </div>
            </div>

            {selBreak.description && (
              <div style={{ fontSize:12, color:"#6a8090", lineHeight:1.6 }}>
                {selBreak.description}
              </div>
            )}

            {clipData?.presigned_url ? (
              <ClipPlayer url={clipData.presigned_url} />
            ) : (
              <div style={{ background:"#060d1a", borderRadius:8, aspectRatio:"16/9",
                            display:"flex", alignItems:"center", justifyContent:"center",
                            color:"#3a5070", fontSize:13 }}>
                {selBreak.video_clip_id ? "Loading clip…" : "No clip available for this break."}
              </div>
            )}

            {clipData && (
              <div style={{ display:"grid", gridTemplateColumns:"repeat(3,1fr)", gap:8 }}>
                {[
                  ["Camera",   clipData.camera_id],
                  ["Duration", clipData.duration_sec ? `${clipData.duration_sec}s` : "—"],
                  ["SHA-256",  clipData.sha256 ? clipData.sha256.slice(0,16)+"…" : "—"],
                ].map(([k,v]) => (
                  <div key={k} style={{ background:"#060d1a", borderRadius:6, padding:"8px 12px" }}>
                    <div style={{ fontSize:10, color:"#3a5070", textTransform:"uppercase",
                                  letterSpacing:"0.08em", marginBottom:3 }}>{k}</div>
                    <div style={{ fontSize:12, color:"#8aa0b0",
                                  fontFamily:"'IBM Plex Mono',monospace" }}>{v}</div>
                  </div>
                ))}
              </div>
            )}
          </>
        )}
      </div>
    </div>
  );
}
