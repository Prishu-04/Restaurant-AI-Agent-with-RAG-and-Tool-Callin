import { ImageResponse } from "next/og";

export const size = { width: 180, height: 180 };
export const contentType = "image/png";

export default function AppleIcon() {
  return new ImageResponse(
    <div style={{
      width: "100%", height: "100%", display: "flex", alignItems: "center", justifyContent: "center",
      borderRadius: 42, background: "#2b211c", color: "#fbf8f3", fontFamily: "Georgia, serif", fontSize: 74,
    }}>ST</div>,
    size,
  );
}
