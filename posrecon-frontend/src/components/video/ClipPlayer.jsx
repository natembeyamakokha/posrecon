import ReactPlayer from "react-player";

export default function ClipPlayer({ url }) {
  if (!url) return <div style={{ color:"#4a6080", fontSize:12 }}>No clip URL available.</div>;
  return (
    <div style={{ borderRadius:8, overflow:"hidden", background:"#000",
                  border:"1px solid #1a2640", aspectRatio:"16/9" }}>
      <ReactPlayer
        url={url}
        controls
        width="100%"
        height="100%"
        config={{ file: { attributes: { controlsList:"nodownload" } } }}
      />
    </div>
  );
}
