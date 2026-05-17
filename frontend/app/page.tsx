"use client";
// "use client" 是 Next.js 13+ 的指令，必须写在文件第一行。
// Next.js 默认所有组件在服务器端渲染（Server Component），
// 加上 "use client" 后变成客户端组件（Client Component），
// 才能使用 useState 等 React Hooks 和绑定交互事件。
// 规则：只要有交互逻辑，就需要加这一行。

import { useState } from "react";
// useState 是 React 最基础的 Hook，用来管理组件内部的状态。
// 状态变化时，React 会自动重新渲染组件，更新 UI。

import ChatBox from "./components/ChatBox";
import DocumentUpload from "./components/DocumentUpload";
// 导入子组件。相对路径 "./components/ChatBox" 表示
// 当前目录（app/）下的 components/ChatBox.tsx。


export default function Home() {
  // export default 表示这是文件的默认导出。
  // Next.js 会自动把 app/page.tsx 的默认导出当作首页渲染。

  const [docsRefreshKey, setDocsRefreshKey] = useState(0);
  // docsRefreshKey 是一个数字，初始值 0，作用是"刷新信号"。
  //
  // 背景问题：
  //   DocumentUpload 和 ChatBox 是兄弟组件，互相感知不到对方。
  //   用户上传新文档后，ChatBox 怎么知道要刷新文档列表？
  //
  // 解决方案（状态提升）：
  //   把触发刷新的状态放在共同父组件（Home）里。
  //   DocumentUpload 上传成功 → 调用 onUploaded 回调
  //   → Home 把 docsRefreshKey 加 1
  //   → ChatBox 收到新 docsRefreshKey → 重新拉取文档列表。
  //
  // 为什么用数字不用布尔？
  //   布尔只能 true/false，第二次上传时还是 true，不触发变化。
  //   数字每次 +1 都是新值，能触发任意多次。

  return (
    <>
      {/* <></> 是 React Fragment，不渲染成真实 DOM，
          用来满足 JSX 只能有一个根元素的要求。 */}

      <style>{`
        @import url('https://fonts.googleapis.com/css2?family=Noto+Serif+SC:wght@700&display=swap');
        /* 从 Google Fonts 加载思源宋体，用于中文标题。
           @import 必须在 style 最顶部。 */

        .page-bg {
          min-height: 100vh;
          /* 100vh = 视口高度 100%，背景铺满整屏。 */

          background:
            radial-gradient(ellipse at 20% 10%, rgba(20,184,166,0.18) 0%, transparent 55%),
            radial-gradient(ellipse at 80% 80%, rgba(14,165,233,0.15) 0%, transparent 55%),
            radial-gradient(ellipse at 60% 20%, rgba(56,189,178,0.1) 0%, transparent 40%),
            linear-gradient(160deg, #f0fdfa 0%, #e0f2fe 100%);
          /* 四层背景叠加：
             前三层是径向渐变光晕（左上蓝绿、右下蓝、中上青）。
             最后一层是整体线性渐变底色（薄荷绿→天蓝）。 */

          padding: 48px 16px 80px;
          /* 上 48px，左右 16px（移动端留白），下 80px。 */
        }

        .page-inner {
          max-width: 680px;
          margin: 0 auto;
          /* 限制内容最大宽度 680px，水平居中。 */
        }

        .page-header {
          text-align: center;
          margin-bottom: 40px;
        }

        .page-eyebrow {
          display: inline-block;
          /* inline-block：能设置内边距，又不独占一行，方便居中。 */
          font-size: 12px;
          font-weight: 600;
          letter-spacing: 0.16em;
          /* 字间距放大，让全大写字母更易读。 */
          text-transform: uppercase;
          color: #0d9488;
          background: rgba(20,184,166,0.1);
          border: 1px solid rgba(20,184,166,0.2);
          padding: 5px 16px;
          border-radius: 100px;
          /* 足够大的圆角 = 胶囊形状。 */
          margin-bottom: 16px;
        }

        .page-title {
          font-family: 'Georgia', 'Noto Serif SC', serif;
          /* 字体回退：Georgia（西文衬线）→ 思源宋体（中文）→ 系统衬线。 */
          font-size: 38px;
          font-weight: 700;
          line-height: 1.2;
          background: linear-gradient(135deg, #0f766e 0%, #0369a1 100%);
          -webkit-background-clip: text;
          -webkit-text-fill-color: transparent;
          background-clip: text;
          /* 渐变文字三步：
             1. 给元素设置渐变背景
             2. background-clip: text 把背景裁剪成文字轮廓
             3. text-fill-color: transparent 让文字本体透明露出背景 */
          margin-bottom: 12px;
        }

        .page-subtitle {
          font-size: 15px;
          color: #5eead4;
          line-height: 1.6;
        }

        .deco-line {
          width: 60px;
          height: 3px;
          background: linear-gradient(90deg, #14b8a6, #0ea5e9);
          border-radius: 100px;
          margin: 20px auto 0;
          /* 上边距 20px，auto 左右居中，下边距 0。 */
        }
      `}</style>

      <div className="page-bg">
        <div className="page-inner">

          <div className="page-header">
            <div className="page-eyebrow">RAG · 检索增强生成</div>
            <h1 className="page-title">
              公司文档<br/>智能问答
            </h1>
            <p className="page-subtitle">上传文档，用自然语言与你的知识库对话</p>
            <div className="deco-line" />
          </div>

          <DocumentUpload
            onUploaded={() => setDocsRefreshKey((k) => k + 1)}
            // 上传成功后执行：把 docsRefreshKey 加 1。
            // (k) => k + 1 是函数式更新，基于当前值计算，比直接写 +1 更安全。
          />

          <ChatBox docsRefreshKey={docsRefreshKey} />
          {/* 把 docsRefreshKey 作为 prop 传下去，
              每次变化 ChatBox 都会重新拉取文档列表。 */}

        </div>
      </div>
    </>
  );
}
