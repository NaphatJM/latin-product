"use client";

import { useEffect, useRef } from "react";
import { mountHabitat } from "../../../demos/furniture-mvp/app.js";
import "../../../demos/furniture-mvp/style.css";

export default function HabitatEditor() {
  const editorRef = useRef<HTMLDivElement>(null);

  useEffect(() => {
    if (editorRef.current) {
      return mountHabitat(editorRef.current, { assetBase: "/furniture-mvp/" }).dispose;
    }
  }, []);

  return (
    <div className="habitat-editor" lang="en" ref={editorRef} tabIndex={-1}>
      <header className="header">
        <div className="brand">
          <div className="brand-icon">
            <svg viewBox="0 0 32 32">
              <path d="M5 14 16 5l11 9v13H5zM16 5v22M5 14l11 8 11-8" fill="none" stroke="currentColor" strokeWidth="1.8" strokeLinejoin="round" />
            </svg>
          </div>
          <div>
            <strong>
              habitat
              <span>
                .
              </span>
            </strong>
            <small>
              ROOM PLANNER
            </small>
          </div>
        </div>
        <div className="project">
          <span className="live-dot">
          </span>
          <span id="activeTemplateHeader">
            Simple room
          </span>
          <span className="muted">
            · Local MVP
          </span>
        </div>
        <div className="actions">
          <button id="openCart" className="cart-trigger" aria-label="Open shopping cart" aria-haspopup="dialog">
            <svg viewBox="0 0 24 24" width="17" height="17" fill="none" stroke="currentColor" strokeWidth="1.7" strokeLinecap="round" strokeLinejoin="round" aria-hidden="true">
              <path d="M2 3h3l3 12h11l3-9H6" />
              <circle cx="9" cy="20" r="1.4" />
              <circle cx="18" cy="20" r="1.4" />
            </svg>
             Cart
            <span id="cartCount" aria-live="polite">
              0
            </span>
          </button>
          <button id="undo" title="Undo">
            ↶
          </button>
          <button id="import">
            Import
          </button>
          <button id="export">
            Export JSON
          </button>
          <button className="primary" id="save">
            Save layout
          </button>
        </div>
      </header>
      <div className="workspace">
        <aside className="catalog panel">
          <nav className="library-tabs" aria-label="Library sections">
            <button id="furnitureTab" className="selected" aria-pressed="true">
              Furniture
            </button>
            <button id="templatesTab" aria-pressed="false">
              Templates
              <span>
                1
              </span>
            </button>
          </nav>
          <div id="furnitureSection">
            <div className="side-head">
              <div className="kicker">
                THE COLLECTION
              </div>
              <h1>
                Furniture library
              </h1>
              <p>
                Choose a piece to make the room yours.
              </p>
              <div className="search">
                <span>
                  ⌕
                </span>
                <input id="search" placeholder="Search furniture" aria-label="Search furniture" />
              </div>
              <nav id="filters" aria-label="Furniture categories">
              </nav>
              <div className="count">
                <span id="resultCount">
                  3 pieces
                </span>
                <span>
                  LOCAL CATALOG
                </span>
              </div>
            </div>
            <div id="products">
            </div>
            <div className="catalog-note">
              <strong>
                Local product photos
              </strong>
              <p>
                Photos are matched by filename. Store sources are examples, not verified listings.
              </p>
              <button id="chooseProductPhotos" className="full">
                Choose product photos
              </button>
            </div>
          </div>
          <section id="templateSection" hidden>
            <div className="side-head">
              <div className="kicker">
                START WITH A SPACE
              </div>
              <h1>
                Room templates
              </h1>
              <p>
                Choose a starting room and make it yours.
              </p>
              <div className="count">
                <span id="templateCount">
                  1 template
                </span>
                <span>
                  LOCAL LIBRARY
                </span>
              </div>
            </div>
            <div id="templateList">
            </div>
            <div className="catalog-note">
              <strong>
                More rooms can be added later.
              </strong>
              <p>
                Choose the dedicated template_room.glb.
              </p>
            </div>
          </section>
        </aside>
        <section className="main" aria-label="Room viewport and placement">
          <div className="scene-head">
            <div>
              <div className="kicker">
                YOUR SPACE
              </div>
              <h2 id="activeTemplateTitle">
                Simple room
              </h2>
              <span id="roomDimensions" className="muted">
                Loading model dimensions…
              </span>
            </div>
            <div className="room-actions">
              <button id="resetRoom">
                Simple room
              </button>
              <button id="calibrate">
                Set room scale
              </button>
              <button className="primary" id="uploadRoom">
                ＋ Upload room photo
              </button>
            </div>
          </div>
          <section className="viewport">
            <canvas id="canvas" aria-label="3D room editor" tabIndex={0}>
            </canvas>
            <div className="viewport-tools">
              <div className="toolgroup">
                <button id="top">
                  Top
                </button>
                <button id="perspective">
                  3D
                </button>
                <button id="fit">
                  Fit
                </button>
              </div>
            </div>
            <div className="view-settings">
              <label>
                <input id="cutaway" type="checkbox" defaultChecked />
                 Cutaway
              </label>
              <label>
                <input id="originalBed" type="checkbox" defaultChecked />
                 Original bed
              </label>
            </div>
            <div className="axis">
              <span style={{ color: "#b36a51" }}>
                X
              </span>
              <span style={{ color: "#668365" }}>
                Y ↑
              </span>
              <span style={{ color: "#5e81ac" }}>
                Z
              </span>
            </div>
            <div className="scene-tip" id="sceneTip">
              Drag furniture to move · Green ring to rotate · Room boundary on · Background to orbit
            </div>
            <div id="loading" className="loading">
              Loading local GLB models…
            </div>
          </section>
          <div id="roomNotice" className="room-notice" hidden>
            <span id="roomNoticeText">
            </span>
            <button id="chooseModels">
              Choose local GLBs
            </button>
          </div>
          <div className="scene-footer">
            <div>
              <span className="live-dot">
              </span>
              <span id="sceneStatus">
                Loading…
              </span>
            </div>
            <span id="rendererLabel">
              3D viewport
            </span>
          </div>
          <section className="placed">
            <div className="placed-head">
              <h3>
                In your room
                <span id="placedCount">
                  0
                </span>
              </h3>
              <button id="clear" className="quiet">
                Clear added items
              </button>
            </div>
            <div id="placedList">
            </div>
          </section>
        </section>
        <aside className="inspector panel" id="inspector">
        </aside>
      </div>
      <footer>
        <span>
          HABITAT / LOCAL PROTOTYPE
        </span>
        <span id="message" role="status">
          Assets are served locally · No external requests
        </span>
        <span>
          DESIGN PRESETS · NOT RETAIL LISTINGS
        </span>
      </footer>
      <input id="importFile" type="file" accept="application/json,.json" hidden />
      <input id="templatePreviewFile" type="file" accept="image/png,image/jpeg,image/webp" hidden />
      <input id="productPhotoFiles" type="file" accept="image/png,image/jpeg,image/webp" multiple hidden />
      <input id="photoFile" type="file" accept="image/png,image/jpeg,image/webp" hidden />
      <input id="logoFile" type="file" accept="image/png,image/jpeg,image/webp" hidden />
      <dialog id="cartDialog" aria-labelledby="cartTitle">
        <div className="cart-header">
          <div>
            <div className="kicker">
              YOUR ROOM · SHOPPING LIST
            </div>
            <h2 id="cartTitle">
              Your cart
              <span id="cartTitleCount">
                0
              </span>
            </h2>
          </div>
          <button id="closeCart" aria-label="Close cart">
            ×
          </button>
        </div>
        <p className="cart-intro">
          Every item added to your room appears here automatically.
        </p>
        <div id="cartItems">
        </div>
        <div className="cart-summary">
          <span>
            Total furniture
          </span>
          <strong id="cartTotal">
            0 items
          </strong>
        </div>
        <p className="cart-note">
          Quantities and styles stay synced with your room. Prices and checkout are not available in this local MVP.
        </p>
        <button className="primary full" id="continueDesign">
          Continue decorating
        </button>
      </dialog>
      <dialog id="templateResetDialog" aria-labelledby="templateResetTitle">
        <div className="kicker">
          ROOM TEMPLATE
        </div>
        <h2 id="templateResetTitle">
          Start with a fresh room?
        </h2>
        <p>
          This restores the original template and removes added furniture from the room and cart. Your product photos and store data will remain. You can undo this action.
        </p>
        <div className="dialog-actions">
          <button id="cancelTemplateReset">
            Cancel
          </button>
          <button id="confirmTemplateReset" className="primary">
            Start fresh
          </button>
        </div>
      </dialog>
      <dialog id="sourceDialog">
        <form id="sourceForm">
          <div className="kicker">
            CATALOG DATA
          </div>
          <h2>
            Edit product source
          </h2>
          <p>
            Use real store information only when you have verified it. This updates local catalog metadata, not the GLB.
          </p>
          <label>
            Store type
            <select id="sourceType">
              <option value="local">
                Local store
              </option>
              <option value="shopee">
                Shopee
              </option>
              <option value="lazada">
                Lazada
              </option>
              <option value="official">
                Official retailer
              </option>
              <option value="unknown">
                Unknown
              </option>
            </select>
          </label>
          <label>
            Store name
            <input id="sourceName" required maxLength={100} />
          </label>
          <label>
            Verified product / store URL (optional)
            <input id="sourceURL" type="url" placeholder="https://..." />
          </label>
          <label className="check">
            <input id="sourceVerified" type="checkbox" />
             I verified the store association and URL
          </label>
          <button type="button" id="uploadLogo" className="full">
            Upload authorized source image
          </button>
          <p>
            Marketplace: platform logo. Local: store profile, or the shared local icon if none is supplied.
          </p>
          <div className="dialog-actions">
            <button type="button" id="cancelSource">
              Cancel
            </button>
            <button className="primary" type="submit">
              Save source
            </button>
          </div>
        </form>
      </dialog>
      <dialog id="scaleDialog">
        <form id="scaleForm">
          <div className="kicker">
            ROOM CALIBRATION
          </div>
          <h2>
            Set reference width
          </h2>
          <p>
            The current GLB dimensions are model estimates. Enter one measured width to scale the entire room uniformly. Furniture keeps its own preset dimensions.
          </p>
          <label>
            Measured room width (cm)
            <input type="number" id="widthInput" min="100" max="2000" step="1" required />
          </label>
          <div className="dialog-actions">
            <button type="button" id="cancelScale">
              Cancel
            </button>
            <button className="primary" type="submit">
              Apply scale
            </button>
          </div>
        </form>
      </dialog>
      <input id="roomPhotoFile" type="file" accept="image/jpeg,image/png,image/webp" hidden />
      <input id="modelFiles" type="file" accept=".glb" multiple hidden />
      <dialog id="roomUploadDialog" aria-labelledby="roomUploadTitle">
        <div className="kicker">
          PHOTO TO 3D · MVP DEMO
        </div>
        <h2 id="roomUploadTitle">
          Upload your room
        </h2>
        <p>
          Choose a room photo to preview the reconstruction flow. This local demo loads a prebuilt personal_room.glb; it does not generate a new model from the photo.
        </p>
        <button id="pickRoomPhoto" className="room-drop full">
          <span id="roomPhotoEmpty">
            ＋ Choose room photo
            <br />
            <small>
              JPG, PNG or WebP · up to 15 MB
            </small>
          </span>
          <img id="roomPhotoPreview" alt="Your selected room photo" hidden />
        </button>
        <p id="roomUploadStatus" role="status">
          Your photo stays in this browser.
        </p>
        <div className="dialog-actions">
          <button id="cancelRoomUpload">
            Cancel
          </button>
          <button id="generateRoom" className="primary" disabled>
            Preview 3D room
          </button>
        </div>
      </dialog>
      <dialog id="roomSwitchDialog">
        <div className="kicker">
          SWITCH ROOM
        </div>
        <h2>
          Start a different room?
        </h2>
        <p>
          Changing rooms clears the placed furniture and cart. Undo restores the previous room and its furniture.
        </p>
        <div className="dialog-actions">
          <button id="cancelRoomSwitch">
            Cancel
          </button>
          <button id="confirmRoomSwitch" className="primary">
            Switch room
          </button>
        </div>
      </dialog>
    </div>
  );
}
