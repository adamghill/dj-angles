// Run with `just test-js`. Uses a small fake DOM so that there are no dependencies to install.
import assert from "node:assert/strict"
import { readFileSync } from "node:fs"
import { beforeEach, test } from "node:test"
import vm from "node:vm"

const source = readFileSync(
  new URL("../../src/dj_angles/static/dj_angles/js/ajax-form.js", import.meta.url),
  "utf8",
)

let AjaxForm
let requests
let response
let contentType
let warnings

beforeEach(() => {
  requests = []
  warnings = []
  response = "<p>new</p>"
  contentType = "text/html; charset=utf-8"

  vm.runInNewContext(source, {
    URL,
    URLSearchParams,
    CustomEvent,
    console: { warn: (error) => warnings.push(error) },
    setTimeout: (callback) => callback(),
    FormData: class {
      constructor(form) {
        this.entries = [...form.data]
      }
      append(...entry) {
        this.entries.push(entry)
      }
      [Symbol.iterator]() {
        return this.entries[Symbol.iterator]()
      }
    },
    fetch: async (url, options) => {
      requests.push({ url, ...options })
      return {
        ok: true,
        headers: { get: (name) => (name === "Content-Type" ? contentType : null) },
        text: async () => response,
      }
    },
    HTMLElement: class {
      attributes = {}
      hasAttribute(name) {
        return name in this.attributes
      }
      setAttribute(name, value) {
        this.attributes[name] = { value }
      }
      removeAttribute(name) {
        delete this.attributes[name]
      }
      dispatchEvent() {}
    },
    customElements: { get: () => undefined, define: (_, element) => (AjaxForm = element) },
  })
})

function createForm(options = {}) {
  return {
    action: "https://example.com/submit?page=1",
    method: "post",
    enctype: "application/x-www-form-urlencoded",
    data: [["title", "a b"]],
    listeners: [],
    addEventListener(name) {
      this.listeners.push(name)
    },
    ...options,
  }
}

async function submit(form, { swap = "outerHTML", submitter = null, isError = false } = {}) {
  const element = new AjaxForm()
  element.swap = swap
  element.querySelector = () => form
  element.connectedCallback()
  element.onsubmit({ preventDefault() {}, submitter })
  await new Promise((resolve) => setImmediate(resolve))

  assert.equal(warnings.length, isError ? 1 : 0, warnings[0])
  warnings = []
  assert.equal(element.isDisabled(), false)
  return element
}

test("POST sends the encoded form and the submitter", async () => {
  await submit(createForm(), { submitter: { name: "action", value: "save" } })

  assert.equal(requests[0].body, "title=a+b&action=save")
  assert.equal(requests[0].headers["Content-type"], "application/x-www-form-urlencoded")
})

test("a form submitted without a button is sent", async () => {
  await submit(createForm())
  assert.equal(requests[0].body, "title=a+b")
})

test("a button without a name is not sent", async () => {
  await submit(createForm(), { submitter: { name: "", value: "" } })
  assert.equal(requests[0].body, "title=a+b")
})

test("GET sends the form in the URL, replacing the query string, without a body", async () => {
  await submit(createForm({ method: "get" }))

  assert.equal(requests[0].url, "https://example.com/submit?title=a+b")
  assert.equal(requests[0].body, undefined)
})

test("multipart forms send FormData so that files are uploaded", async () => {
  await submit(createForm({ enctype: "multipart/form-data" }))

  assert.deepEqual([...requests[0].body], [["title", "a b"]])
  assert.equal(requests[0].headers["Content-type"], undefined)
  assert.equal(requests[0].headers["X-Requested-With"], "XMLHttpRequest")
})

test("outerHTML replaces the element", async () => {
  const element = await submit(createForm())

  assert.equal(element.outerHTML, "<p>new</p>")
  assert.equal(element.innerHTML, undefined)
})

test("innerHTML replaces the content and listens to the new form", async () => {
  const form = createForm()
  const element = await submit(form, { swap: "innerHTML" })

  assert.equal(element.innerHTML, "<p>new</p>")
  assert.equal(element.outerHTML, undefined)
  assert.deepEqual(form.listeners, ["submit", "submit"])
})

test("a response that isn't HTML is not put on the page", async () => {
  for (contentType of ["application/json", "text/plain", "text/html-not", null]) {
    for (const swap of ["outerHTML", "innerHTML"]) {
      const element = await submit(createForm(), { swap, isError: true })

      assert.equal(element.outerHTML, undefined)
      assert.equal(element.innerHTML, undefined)
    }
  }
})
