export const CUSTOM_NODE_EVENT = 'autospider-plugin-nodes-change'

export function emitCustomNodeChange() {
  window.dispatchEvent(new CustomEvent(CUSTOM_NODE_EVENT))
}
