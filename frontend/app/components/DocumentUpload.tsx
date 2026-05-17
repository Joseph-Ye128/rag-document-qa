"use client";
// 有 useState、useRef、事件处理，必须是客户端组件。

import { useState, useRef } from "react";
// useState — 管理状态（上传中、提示信息、拖拽状态）
// useRef   — 持有对 DOM 元素的引用，这里用来操控隐藏的 file input


// ── Props 类型定义 ──────────────────────────────────────────────────────────

interface Props {
  onUploaded: () => void;
  // onUploaded 是父组件（page.tsx）传进来的回调函数。
  // 上传成功后调用它，通知父组件刷新文档列表。
  // () => void 表示：无参数，无返回值的函数。
}


export default function DocumentUpload({ onUploaded }: Props) {
  // { onUploaded }: Props 是解构赋值 + 类型注解的写法，
  // 从 props 对象里取出 onUploaded，并标注它的类型是 Props 接口。

  // ── 状态定义 ──────────────────────────────────────────────────────────────

  const [uploading, setUploading] = useState(false);
  // uploading: 是否正在上传中。
  // true  → 按钮显示"上传中..."并禁用，防止重复提交。
  // false → 按钮正常显示"选择文件"。

  const [msg, setMsg] = useState("");
  // msg: 上传结果提示信息。
  // 成功时："✓ 文档已索引"
  // 失败时："✗ 具体错误信息"
  // 初始空字符串，不显示任何提示。

  const [dragOver, setDragOver] = useState(false);
  // dragOver: 用户是否正在把文件拖到上传区域上方。
  // true  → 上传区域高亮，给用户视觉反馈。
  // false → 正常状态。

  const fileRef = useRef<HTMLInputElement>(null);
  // useRef 创建一个"引用"，可以直接访问 DOM 元素。
  // <HTMLInputElement> 是 TypeScript 泛型，指定引用的元素类型。
  // 初始值 null，挂载后指向真实的 <input type="file"> 元素。
  //
  // 为什么需要 ref？
  //   文件选择框（<input type="file">）样式很丑且难以自定义。
  //   我们把它隐藏起来（display: none），
  //   用自定义按钮点击时调用 fileRef.current?.click() 来触发它。
  //   这是前端隐藏原生文件选择框的标准技巧。


  // ── 核心上传逻辑 ──────────────────────────────────────────────────────────

  const handleFile = async (file: File) => {
    // 接收一个 File 对象，执行上传。
    // 抽取成独立函数是因为两种方式都会用到它：
    //   1. 点击按钮选文件（onChange 事件）
    //   2. 拖拽文件放下（onDrop 事件）

    setUploading(true);
    setMsg("");
    // 开始上传：设置加载状态，清空上次的提示信息。

    const form = new FormData();
    form.append("file", file);
    // FormData 是浏览器内置的类，专门用来构造文件上传请求。
    // form.append("file", file) 把文件加入表单，
    // "file" 这个字段名必须和后端 FastAPI 接口里的参数名一致：
    //   def upload_document(file: UploadFile = File(...))

    const res = await fetch("/api/documents/upload", {
      method: "POST",
      body: form,
      // 注意：上传文件不需要设置 Content-Type，
      // 浏览器会自动设置为 multipart/form-data（包含分隔符信息）。
      // 如果手动设置 Content-Type 反而会出错。
    });

    const data = await res.json();
    // res.json() 解析响应体中的 JSON 数据，返回 Promise，用 await 等待结果。
    // data 的结构：{ filename: "xxx.pdf", status: "ok"/"error", message: "..." }

    setMsg(data.status === "ok" ? `✓ ${data.message}` : `✗ ${data.message}`);
    // 三元运算符：status 是 "ok" 就显示 ✓，否则显示 ✗。
    // 模板字符串 `✓ ${data.message}` 把变量嵌入字符串。

    setUploading(false);
    onUploaded();
    // 无论成功失败都调用 onUploaded()，通知父组件刷新文档列表。
    // 即使上传失败，也要刷新，因为可能是重复上传同一文件。
  };


  const upload = async (e: React.ChangeEvent<HTMLInputElement>) => {
    // 点击选文件后触发的 onChange 处理函数。
    // React.ChangeEvent<HTMLInputElement> 是事件对象的类型。

    const file = e.target.files?.[0];
    // e.target.files 是用户选择的文件列表（FileList 类型）。
    // ?.[0] 是可选链 + 下标访问：
    //   如果 files 不为 null/undefined，取第一个文件；
    //   否则返回 undefined。
    // 这里只处理第一个文件，不支持多选。

    if (!file) return;
    // 用户打开文件选择框又取消了，files 为空，直接返回。

    await handleFile(file);
  };


  const onDrop = async (e: React.DragEvent) => {
    // 拖拽放下文件时触发的处理函数。
    // React.DragEvent 是拖拽事件的类型。

    e.preventDefault();
    // 必须调用，阻止浏览器默认行为（默认会在新标签页打开文件）。

    setDragOver(false);
    // 文件放下了，退出拖拽高亮状态。

    const file = e.dataTransfer.files?.[0];
    // e.dataTransfer 是拖拽传输对象，包含拖拽的文件列表。
    // 和 input 的 files 一样，取第一个文件。

    if (!file) return;
    await handleFile(file);
  };


  return (
    <>
      <style>{`
        .upload-card {
          background: rgba(255,255,255,0.72);
          backdrop-filter: blur(18px);
          /* 毛玻璃效果：背景半透明 + 模糊，透出底层渐变背景。 */
          border: 1.5px solid rgba(56,189,178,0.25);
          border-radius: 20px;
          padding: 28px 32px;
          margin-bottom: 20px;
          box-shadow: 0 4px 32px rgba(20,184,166,0.08);
          transition: box-shadow 0.3s;
          /* transition 让 box-shadow 变化时有 0.3s 的过渡动画。 */
        }
        .upload-card:hover {
          box-shadow: 0 8px 40px rgba(20,184,166,0.14);
          /* 鼠标悬停时阴影加深，产生"浮起"效果。 */
        }
        .upload-label {
          font-size: 13px;
          font-weight: 600;
          letter-spacing: 0.12em;
          text-transform: uppercase;
          color: #0d9488;
          margin-bottom: 6px;
        }
        .upload-title {
          font-family: 'Georgia', serif;
          font-size: 22px;
          font-weight: 700;
          color: #134e4a;
          margin-bottom: 20px;
        }
        .drop-zone {
          border: 2px dashed rgba(20,184,166,0.35);
          /* 虚线边框，视觉上暗示"可以拖放"。 */
          border-radius: 14px;
          padding: 32px 20px;
          text-align: center;
          cursor: pointer;
          /* cursor: pointer 鼠标移入变手型，暗示可点击。 */
          transition: all 0.25s;
          background: rgba(240,253,250,0.6);
        }
        .drop-zone.drag-over {
          border-color: #14b8a6;
          background: rgba(204,251,241,0.5);
          transform: scale(1.01);
          /* 拖拽悬停时：边框变实、背景变深、轻微放大，给用户反馈。 */
        }
        .drop-zone:hover {
          border-color: #14b8a6;
          background: rgba(204,251,241,0.4);
        }
        .upload-icon { font-size: 36px; margin-bottom: 10px; display: block; }
        .drop-text { font-size: 14px; color: #5eead4; font-weight: 500; margin-bottom: 4px; }
        .drop-hint { font-size: 12px; color: #99f6e4; }
        .upload-btn {
          margin-top: 14px;
          display: inline-block;
          background: linear-gradient(135deg, #14b8a6 0%, #0ea5e9 100%);
          color: white;
          font-size: 13px;
          font-weight: 600;
          padding: 10px 28px;
          border-radius: 100px;
          border: none;
          cursor: pointer;
          box-shadow: 0 4px 16px rgba(14,165,233,0.25);
          transition: all 0.2s;
        }
        .upload-btn:hover:not(:disabled) {
          transform: translateY(-1px);
          /* 悬停上移 1px + 阴影加深 = 按钮"浮起"效果。 */
          box-shadow: 0 6px 24px rgba(14,165,233,0.35);
        }
        .upload-btn:disabled { opacity: 0.6; cursor: not-allowed; }
        /* 禁用状态：半透明 + 禁止光标，防止用户误操作。 */
        .upload-msg {
          margin-top: 14px;
          font-size: 13px;
          font-weight: 500;
          padding: 8px 16px;
          border-radius: 8px;
          display: inline-block;
        }
        .upload-msg.ok { background: rgba(204,251,241,0.7); color: #0f766e; }
        .upload-msg.err { background: rgba(254,226,226,0.7); color: #dc2626; }
        .formats { margin-top: 16px; display: flex; gap: 8px; flex-wrap: wrap; }
        .fmt-tag {
          font-size: 11px;
          font-weight: 600;
          padding: 3px 10px;
          border-radius: 100px;
          background: rgba(20,184,166,0.1);
          color: #0d9488;
          border: 1px solid rgba(20,184,166,0.2);
        }
      `}</style>

      <div className="upload-card">
        <div className="upload-label">文档管理</div>
        <div className="upload-title">上传你的文档</div>

        {/* 拖拽上传区域 */}
        <div
          className={`drop-zone ${dragOver ? "drag-over" : ""}`}
          // 动态 className：dragOver 为 true 时加上 "drag-over" 类，触发高亮样式。
          // 模板字符串实现条件类名。

          onDragOver={(e) => { e.preventDefault(); setDragOver(true); }}
          // 鼠标拖着文件经过区域时持续触发。
          // e.preventDefault() 必须调用，否则 onDrop 不会触发。
          // setDragOver(true) 触发高亮。

          onDragLeave={() => setDragOver(false)}
          // 文件拖离区域时，取消高亮。

          onDrop={onDrop}
          // 文件放下时，执行上传。

          onClick={() => fileRef.current?.click()}
          // 点击区域时，触发隐藏的 file input。
          // fileRef.current?.click() 用可选链，current 为 null 时不报错。
        >
          <span className="upload-icon">📄</span>
          <div className="drop-text">拖拽文件到这里</div>
          <div className="drop-hint">或者点击选择文件</div>
          <button
            className="upload-btn"
            disabled={uploading}
            onClick={(e) => { e.stopPropagation(); fileRef.current?.click(); }}
            // e.stopPropagation() 阻止事件冒泡。
            // 如果不阻止，按钮的点击事件会冒泡到父 div 的 onClick，
            // 导致 fileRef.current?.click() 被调用两次，弹出两次文件选择框。
          >
            {uploading ? "上传中..." : "选择文件"}
            {/* 三元运算符根据状态切换按钮文字。 */}
          </button>
        </div>

        {/* 支持格式标签 */}
        <div className="formats">
          {["PDF", "Word", "TXT", "Markdown"].map((f) => (
            <span key={f} className="fmt-tag">{f}</span>
            // .map() 把数组每个元素渲染成 JSX。
            // key={f} 是 React 要求的唯一标识，帮助 React 高效更新列表。
          ))}
        </div>

        {/* 上传结果提示 */}
        {msg && (
          <div className={`upload-msg ${msg.startsWith("✓") ? "ok" : "err"}`}>
            {msg}
          </div>
          // {msg && (...)} 是短路求值：msg 不为空时才渲染提示框。
          // msg.startsWith("✓") 判断是成功还是失败，应用不同样式。
        )}

        {/* 隐藏的原生文件选择框 */}
        <input
          ref={fileRef}
          // 把 ref 绑定到这个 input，之后可以通过 fileRef.current 访问它。
          type="file"
          accept=".pdf,.docx,.txt,.md"
          // accept 限制文件选择框只显示指定格式的文件（但用户可以绕过）。
          // 后端有独立的格式校验，这里只是改善用户体验。
          onChange={upload}
          style={{ display: "none" }}
          // 隐藏原生样式丑陋的 input，用自定义按钮代替。
        />
      </div>
    </>
  );
}
