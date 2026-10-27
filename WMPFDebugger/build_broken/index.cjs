"use strict";
var __create = Object.create;
var __defProp = Object.defineProperty;
var __getOwnPropDesc = Object.getOwnPropertyDescriptor;
var __getOwnPropNames = Object.getOwnPropertyNames;
var __getProtoOf = Object.getPrototypeOf;
var __hasOwnProp = Object.prototype.hasOwnProperty;
var __commonJS = (cb, mod2) => function __require() {
  try {
    return mod2 || (0, cb[__getOwnPropNames(cb)[0]])((mod2 = { exports: {} }).exports, mod2), mod2.exports;
  } catch (e) {
    throw mod2 = 0, e;
  }
};
var __copyProps = (to, from, except, desc) => {
  if (from && typeof from === "object" || typeof from === "function") {
    for (let key of __getOwnPropNames(from))
      if (!__hasOwnProp.call(to, key) && key !== except)
        __defProp(to, key, { get: () => from[key], enumerable: !(desc = __getOwnPropDesc(from, key)) || desc.enumerable });
  }
  return to;
};
var __toESM = (mod2, isNodeMode, target) => (target = mod2 != null ? __create(__getProtoOf(mod2)) : {}, __copyProps(
  // If the importer is in node compatibility mode or this is not an ESM
  // file that has been converted to a CommonJS file using a Babel-
  // compatible transform (i.e. "__esModule" has not been set), then set
  // "default" to the CommonJS "module.exports" for node compatibility.
  isNodeMode || !mod2 || !mod2.__esModule ? __defProp(target, "default", { value: mod2, enumerable: true }) : target,
  mod2
));

// node_modules/ws/lib/constants.js
var require_constants = __commonJS({
  "node_modules/ws/lib/constants.js"(exports2, module2) {
    "use strict";
    var BINARY_TYPES = ["nodebuffer", "arraybuffer", "fragments"];
    var hasBlob = typeof Blob !== "undefined";
    if (hasBlob) BINARY_TYPES.push("blob");
    module2.exports = {
      BINARY_TYPES,
      EMPTY_BUFFER: Buffer.alloc(0),
      GUID: "258EAFA5-E914-47DA-95CA-C5AB0DC85B11",
      hasBlob,
      kForOnEventAttribute: /* @__PURE__ */ Symbol("kIsForOnEventAttribute"),
      kListener: /* @__PURE__ */ Symbol("kListener"),
      kStatusCode: /* @__PURE__ */ Symbol("status-code"),
      kWebSocket: /* @__PURE__ */ Symbol("websocket"),
      NOOP: () => {
      }
    };
  }
});

// node_modules/ws/lib/buffer-util.js
var require_buffer_util = __commonJS({
  "node_modules/ws/lib/buffer-util.js"(exports2, module2) {
    "use strict";
    var { EMPTY_BUFFER } = require_constants();
    var FastBuffer = Buffer[Symbol.species];
    function concat(list, totalLength) {
      if (list.length === 0) return EMPTY_BUFFER;
      if (list.length === 1) return list[0];
      const target = Buffer.allocUnsafe(totalLength);
      let offset = 0;
      for (let i = 0; i < list.length; i++) {
        const buf = list[i];
        target.set(buf, offset);
        offset += buf.length;
      }
      if (offset < totalLength) {
        return new FastBuffer(target.buffer, target.byteOffset, offset);
      }
      return target;
    }
    function _mask(source, mask, output, offset, length) {
      for (let i = 0; i < length; i++) {
        output[offset + i] = source[i] ^ mask[i & 3];
      }
    }
    function _unmask(buffer, mask) {
      for (let i = 0; i < buffer.length; i++) {
        buffer[i] ^= mask[i & 3];
      }
    }
    function toArrayBuffer(buf) {
      if (buf.length === buf.buffer.byteLength) {
        return buf.buffer;
      }
      return buf.buffer.slice(buf.byteOffset, buf.byteOffset + buf.length);
    }
    function toBuffer(data) {
      toBuffer.readOnly = true;
      if (Buffer.isBuffer(data)) return data;
      let buf;
      if (data instanceof ArrayBuffer) {
        buf = new FastBuffer(data);
      } else if (ArrayBuffer.isView(data)) {
        buf = new FastBuffer(data.buffer, data.byteOffset, data.byteLength);
      } else {
        buf = Buffer.from(data);
        toBuffer.readOnly = false;
      }
      return buf;
    }
    module2.exports = {
      concat,
      mask: _mask,
      toArrayBuffer,
      toBuffer,
      unmask: _unmask
    };
    if (!process.env.WS_NO_BUFFER_UTIL) {
      try {
        const bufferUtil = require("bufferutil");
        module2.exports.mask = function(source, mask, output, offset, length) {
          if (length < 48) _mask(source, mask, output, offset, length);
          else bufferUtil.mask(source, mask, output, offset, length);
        };
        module2.exports.unmask = function(buffer, mask) {
          if (buffer.length < 32) _unmask(buffer, mask);
          else bufferUtil.unmask(buffer, mask);
        };
      } catch (e) {
      }
    }
  }
});

// node_modules/ws/lib/limiter.js
var require_limiter = __commonJS({
  "node_modules/ws/lib/limiter.js"(exports2, module2) {
    "use strict";
    var kDone = /* @__PURE__ */ Symbol("kDone");
    var kRun = /* @__PURE__ */ Symbol("kRun");
    var Limiter = class {
      /**
       * Creates a new `Limiter`.
       *
       * @param {Number} [concurrency=Infinity] The maximum number of jobs allowed
       *     to run concurrently
       */
      constructor(concurrency) {
        this[kDone] = () => {
          this.pending--;
          this[kRun]();
        };
        this.concurrency = concurrency || Infinity;
        this.jobs = [];
        this.pending = 0;
      }
      /**
       * Adds a job to the queue.
       *
       * @param {Function} job The job to run
       * @public
       */
      add(job) {
        this.jobs.push(job);
        this[kRun]();
      }
      /**
       * Removes a job from the queue and runs it if possible.
       *
       * @private
       */
      [kRun]() {
        if (this.pending === this.concurrency) return;
        if (this.jobs.length) {
          const job = this.jobs.shift();
          this.pending++;
          job(this[kDone]);
        }
      }
    };
    module2.exports = Limiter;
  }
});

// node_modules/ws/lib/permessage-deflate.js
var require_permessage_deflate = __commonJS({
  "node_modules/ws/lib/permessage-deflate.js"(exports2, module2) {
    "use strict";
    var zlib = require("zlib");
    var bufferUtil = require_buffer_util();
    var Limiter = require_limiter();
    var { kStatusCode } = require_constants();
    var FastBuffer = Buffer[Symbol.species];
    var TRAILER = Buffer.from([0, 0, 255, 255]);
    var kPerMessageDeflate = /* @__PURE__ */ Symbol("permessage-deflate");
    var kTotalLength = /* @__PURE__ */ Symbol("total-length");
    var kCallback = /* @__PURE__ */ Symbol("callback");
    var kBuffers = /* @__PURE__ */ Symbol("buffers");
    var kError = /* @__PURE__ */ Symbol("error");
    var zlibLimiter;
    var PerMessageDeflate = class {
      /**
       * Creates a PerMessageDeflate instance.
       *
       * @param {Object} [options] Configuration options
       * @param {(Boolean|Number)} [options.clientMaxWindowBits] Advertise support
       *     for, or request, a custom client window size
       * @param {Boolean} [options.clientNoContextTakeover=false] Advertise/
       *     acknowledge disabling of client context takeover
       * @param {Number} [options.concurrencyLimit=10] The number of concurrent
       *     calls to zlib
       * @param {(Boolean|Number)} [options.serverMaxWindowBits] Request/confirm the
       *     use of a custom server window size
       * @param {Boolean} [options.serverNoContextTakeover=false] Request/accept
       *     disabling of server context takeover
       * @param {Number} [options.threshold=1024] Size (in bytes) below which
       *     messages should not be compressed if context takeover is disabled
       * @param {Object} [options.zlibDeflateOptions] Options to pass to zlib on
       *     deflate
       * @param {Object} [options.zlibInflateOptions] Options to pass to zlib on
       *     inflate
       * @param {Boolean} [isServer=false] Create the instance in either server or
       *     client mode
       * @param {Number} [maxPayload=0] The maximum allowed message length
       */
      constructor(options, isServer, maxPayload) {
        this._maxPayload = maxPayload | 0;
        this._options = options || {};
        this._threshold = this._options.threshold !== void 0 ? this._options.threshold : 1024;
        this._isServer = !!isServer;
        this._deflate = null;
        this._inflate = null;
        this.params = null;
        if (!zlibLimiter) {
          const concurrency = this._options.concurrencyLimit !== void 0 ? this._options.concurrencyLimit : 10;
          zlibLimiter = new Limiter(concurrency);
        }
      }
      /**
       * @type {String}
       */
      static get extensionName() {
        return "permessage-deflate";
      }
      /**
       * Create an extension negotiation offer.
       *
       * @return {Object} Extension parameters
       * @public
       */
      offer() {
        const params = {};
        if (this._options.serverNoContextTakeover) {
          params.server_no_context_takeover = true;
        }
        if (this._options.clientNoContextTakeover) {
          params.client_no_context_takeover = true;
        }
        if (this._options.serverMaxWindowBits) {
          params.server_max_window_bits = this._options.serverMaxWindowBits;
        }
        if (this._options.clientMaxWindowBits) {
          params.client_max_window_bits = this._options.clientMaxWindowBits;
        } else if (this._options.clientMaxWindowBits == null) {
          params.client_max_window_bits = true;
        }
        return params;
      }
      /**
       * Accept an extension negotiation offer/response.
       *
       * @param {Array} configurations The extension negotiation offers/reponse
       * @return {Object} Accepted configuration
       * @public
       */
      accept(configurations) {
        configurations = this.normalizeParams(configurations);
        this.params = this._isServer ? this.acceptAsServer(configurations) : this.acceptAsClient(configurations);
        return this.params;
      }
      /**
       * Releases all resources used by the extension.
       *
       * @public
       */
      cleanup() {
        if (this._inflate) {
          this._inflate.close();
          this._inflate = null;
        }
        if (this._deflate) {
          const callback = this._deflate[kCallback];
          this._deflate.close();
          this._deflate = null;
          if (callback) {
            callback(
              new Error(
                "The deflate stream was closed while data was being processed"
              )
            );
          }
        }
      }
      /**
       *  Accept an extension negotiation offer.
       *
       * @param {Array} offers The extension negotiation offers
       * @return {Object} Accepted configuration
       * @private
       */
      acceptAsServer(offers) {
        const opts = this._options;
        const accepted = offers.find((params) => {
          if (opts.serverNoContextTakeover === false && params.server_no_context_takeover || params.server_max_window_bits && (opts.serverMaxWindowBits === false || typeof opts.serverMaxWindowBits === "number" && opts.serverMaxWindowBits > params.server_max_window_bits) || typeof opts.clientMaxWindowBits === "number" && !params.client_max_window_bits) {
            return false;
          }
          return true;
        });
        if (!accepted) {
          throw new Error("None of the extension offers can be accepted");
        }
        if (opts.serverNoContextTakeover) {
          accepted.server_no_context_takeover = true;
        }
        if (opts.clientNoContextTakeover) {
          accepted.client_no_context_takeover = true;
        }
        if (typeof opts.serverMaxWindowBits === "number") {
          accepted.server_max_window_bits = opts.serverMaxWindowBits;
        }
        if (typeof opts.clientMaxWindowBits === "number") {
          accepted.client_max_window_bits = opts.clientMaxWindowBits;
        } else if (accepted.client_max_window_bits === true || opts.clientMaxWindowBits === false) {
          delete accepted.client_max_window_bits;
        }
        return accepted;
      }
      /**
       * Accept the extension negotiation response.
       *
       * @param {Array} response The extension negotiation response
       * @return {Object} Accepted configuration
       * @private
       */
      acceptAsClient(response) {
        const params = response[0];
        if (this._options.clientNoContextTakeover === false && params.client_no_context_takeover) {
          throw new Error('Unexpected parameter "client_no_context_takeover"');
        }
        if (!params.client_max_window_bits) {
          if (typeof this._options.clientMaxWindowBits === "number") {
            params.client_max_window_bits = this._options.clientMaxWindowBits;
          }
        } else if (this._options.clientMaxWindowBits === false || typeof this._options.clientMaxWindowBits === "number" && params.client_max_window_bits > this._options.clientMaxWindowBits) {
          throw new Error(
            'Unexpected or invalid parameter "client_max_window_bits"'
          );
        }
        return params;
      }
      /**
       * Normalize parameters.
       *
       * @param {Array} configurations The extension negotiation offers/reponse
       * @return {Array} The offers/response with normalized parameters
       * @private
       */
      normalizeParams(configurations) {
        configurations.forEach((params) => {
          Object.keys(params).forEach((key) => {
            let value = params[key];
            if (value.length > 1) {
              throw new Error(`Parameter "${key}" must have only a single value`);
            }
            value = value[0];
            if (key === "client_max_window_bits") {
              if (value !== true) {
                const num = +value;
                if (!Number.isInteger(num) || num < 8 || num > 15) {
                  throw new TypeError(
                    `Invalid value for parameter "${key}": ${value}`
                  );
                }
                value = num;
              } else if (!this._isServer) {
                throw new TypeError(
                  `Invalid value for parameter "${key}": ${value}`
                );
              }
            } else if (key === "server_max_window_bits") {
              const num = +value;
              if (!Number.isInteger(num) || num < 8 || num > 15) {
                throw new TypeError(
                  `Invalid value for parameter "${key}": ${value}`
                );
              }
              value = num;
            } else if (key === "client_no_context_takeover" || key === "server_no_context_takeover") {
              if (value !== true) {
                throw new TypeError(
                  `Invalid value for parameter "${key}": ${value}`
                );
              }
            } else {
              throw new Error(`Unknown parameter "${key}"`);
            }
            params[key] = value;
          });
        });
        return configurations;
      }
      /**
       * Decompress data. Concurrency limited.
       *
       * @param {Buffer} data Compressed data
       * @param {Boolean} fin Specifies whether or not this is the last fragment
       * @param {Function} callback Callback
       * @public
       */
      decompress(data, fin, callback) {
        zlibLimiter.add((done) => {
          this._decompress(data, fin, (err, result) => {
            done();
            callback(err, result);
          });
        });
      }
      /**
       * Compress data. Concurrency limited.
       *
       * @param {(Buffer|String)} data Data to compress
       * @param {Boolean} fin Specifies whether or not this is the last fragment
       * @param {Function} callback Callback
       * @public
       */
      compress(data, fin, callback) {
        zlibLimiter.add((done) => {
          this._compress(data, fin, (err, result) => {
            done();
            callback(err, result);
          });
        });
      }
      /**
       * Decompress data.
       *
       * @param {Buffer} data Compressed data
       * @param {Boolean} fin Specifies whether or not this is the last fragment
       * @param {Function} callback Callback
       * @private
       */
      _decompress(data, fin, callback) {
        const endpoint = this._isServer ? "client" : "server";
        if (!this._inflate) {
          const key = `${endpoint}_max_window_bits`;
          const windowBits = typeof this.params[key] !== "number" ? zlib.Z_DEFAULT_WINDOWBITS : this.params[key];
          this._inflate = zlib.createInflateRaw({
            ...this._options.zlibInflateOptions,
            windowBits
          });
          this._inflate[kPerMessageDeflate] = this;
          this._inflate[kTotalLength] = 0;
          this._inflate[kBuffers] = [];
          this._inflate.on("error", inflateOnError);
          this._inflate.on("data", inflateOnData);
        }
        this._inflate[kCallback] = callback;
        this._inflate.write(data);
        if (fin) this._inflate.write(TRAILER);
        this._inflate.flush(() => {
          const err = this._inflate[kError];
          if (err) {
            this._inflate.close();
            this._inflate = null;
            callback(err);
            return;
          }
          const data2 = bufferUtil.concat(
            this._inflate[kBuffers],
            this._inflate[kTotalLength]
          );
          if (this._inflate._readableState.endEmitted) {
            this._inflate.close();
            this._inflate = null;
          } else {
            this._inflate[kTotalLength] = 0;
            this._inflate[kBuffers] = [];
            if (fin && this.params[`${endpoint}_no_context_takeover`]) {
              this._inflate.reset();
            }
          }
          callback(null, data2);
        });
      }
      /**
       * Compress data.
       *
       * @param {(Buffer|String)} data Data to compress
       * @param {Boolean} fin Specifies whether or not this is the last fragment
       * @param {Function} callback Callback
       * @private
       */
      _compress(data, fin, callback) {
        const endpoint = this._isServer ? "server" : "client";
        if (!this._deflate) {
          const key = `${endpoint}_max_window_bits`;
          const windowBits = typeof this.params[key] !== "number" ? zlib.Z_DEFAULT_WINDOWBITS : this.params[key];
          this._deflate = zlib.createDeflateRaw({
            ...this._options.zlibDeflateOptions,
            windowBits
          });
          this._deflate[kTotalLength] = 0;
          this._deflate[kBuffers] = [];
          this._deflate.on("data", deflateOnData);
        }
        this._deflate[kCallback] = callback;
        this._deflate.write(data);
        this._deflate.flush(zlib.Z_SYNC_FLUSH, () => {
          if (!this._deflate) {
            return;
          }
          let data2 = bufferUtil.concat(
            this._deflate[kBuffers],
            this._deflate[kTotalLength]
          );
          if (fin) {
            data2 = new FastBuffer(data2.buffer, data2.byteOffset, data2.length - 4);
          }
          this._deflate[kCallback] = null;
          this._deflate[kTotalLength] = 0;
          this._deflate[kBuffers] = [];
          if (fin && this.params[`${endpoint}_no_context_takeover`]) {
            this._deflate.reset();
          }
          callback(null, data2);
        });
      }
    };
    module2.exports = PerMessageDeflate;
    function deflateOnData(chunk) {
      this[kBuffers].push(chunk);
      this[kTotalLength] += chunk.length;
    }
    function inflateOnData(chunk) {
      this[kTotalLength] += chunk.length;
      if (this[kPerMessageDeflate]._maxPayload < 1 || this[kTotalLength] <= this[kPerMessageDeflate]._maxPayload) {
        this[kBuffers].push(chunk);
        return;
      }
      this[kError] = new RangeError("Max payload size exceeded");
      this[kError].code = "WS_ERR_UNSUPPORTED_MESSAGE_LENGTH";
      this[kError][kStatusCode] = 1009;
      this.removeListener("data", inflateOnData);
      this.reset();
    }
    function inflateOnError(err) {
      this[kPerMessageDeflate]._inflate = null;
      if (this[kError]) {
        this[kCallback](this[kError]);
        return;
      }
      err[kStatusCode] = 1007;
      this[kCallback](err);
    }
  }
});

// node_modules/ws/lib/validation.js
var require_validation = __commonJS({
  "node_modules/ws/lib/validation.js"(exports2, module2) {
    "use strict";
    var { isUtf8 } = require("buffer");
    var { hasBlob } = require_constants();
    var tokenChars = [
      0,
      0,
      0,
      0,
      0,
      0,
      0,
      0,
      0,
      0,
      0,
      0,
      0,
      0,
      0,
      0,
      // 0 - 15
      0,
      0,
      0,
      0,
      0,
      0,
      0,
      0,
      0,
      0,
      0,
      0,
      0,
      0,
      0,
      0,
      // 16 - 31
      0,
      1,
      0,
      1,
      1,
      1,
      1,
      1,
      0,
      0,
      1,
      1,
      0,
      1,
      1,
      0,
      // 32 - 47
      1,
      1,
      1,
      1,
      1,
      1,
      1,
      1,
      1,
      1,
      0,
      0,
      0,
      0,
      0,
      0,
      // 48 - 63
      0,
      1,
      1,
      1,
      1,
      1,
      1,
      1,
      1,
      1,
      1,
      1,
      1,
      1,
      1,
      1,
      // 64 - 79
      1,
      1,
      1,
      1,
      1,
      1,
      1,
      1,
      1,
      1,
      1,
      0,
      0,
      0,
      1,
      1,
      // 80 - 95
      1,
      1,
      1,
      1,
      1,
      1,
      1,
      1,
      1,
      1,
      1,
      1,
      1,
      1,
      1,
      1,
      // 96 - 111
      1,
      1,
      1,
      1,
      1,
      1,
      1,
      1,
      1,
      1,
      1,
      0,
      1,
      0,
      1,
      0
      // 112 - 127
    ];
    function isValidStatusCode(code) {
      return code >= 1e3 && code <= 1014 && code !== 1004 && code !== 1005 && code !== 1006 || code >= 3e3 && code <= 4999;
    }
    function _isValidUTF8(buf) {
      const len = buf.length;
      let i = 0;
      while (i < len) {
        if ((buf[i] & 128) === 0) {
          i++;
        } else if ((buf[i] & 224) === 192) {
          if (i + 1 === len || (buf[i + 1] & 192) !== 128 || (buf[i] & 254) === 192) {
            return false;
          }
          i += 2;
        } else if ((buf[i] & 240) === 224) {
          if (i + 2 >= len || (buf[i + 1] & 192) !== 128 || (buf[i + 2] & 192) !== 128 || buf[i] === 224 && (buf[i + 1] & 224) === 128 || // Overlong
          buf[i] === 237 && (buf[i + 1] & 224) === 160) {
            return false;
          }
          i += 3;
        } else if ((buf[i] & 248) === 240) {
          if (i + 3 >= len || (buf[i + 1] & 192) !== 128 || (buf[i + 2] & 192) !== 128 || (buf[i + 3] & 192) !== 128 || buf[i] === 240 && (buf[i + 1] & 240) === 128 || // Overlong
          buf[i] === 244 && buf[i + 1] > 143 || buf[i] > 244) {
            return false;
          }
          i += 4;
        } else {
          return false;
        }
      }
      return true;
    }
    function isBlob(value) {
      return hasBlob && typeof value === "object" && typeof value.arrayBuffer === "function" && typeof value.type === "string" && typeof value.stream === "function" && (value[Symbol.toStringTag] === "Blob" || value[Symbol.toStringTag] === "File");
    }
    module2.exports = {
      isBlob,
      isValidStatusCode,
      isValidUTF8: _isValidUTF8,
      tokenChars
    };
    if (isUtf8) {
      module2.exports.isValidUTF8 = function(buf) {
        return buf.length < 24 ? _isValidUTF8(buf) : isUtf8(buf);
      };
    } else if (!process.env.WS_NO_UTF_8_VALIDATE) {
      try {
        const isValidUTF8 = require("utf-8-validate");
        module2.exports.isValidUTF8 = function(buf) {
          return buf.length < 32 ? _isValidUTF8(buf) : isValidUTF8(buf);
        };
      } catch (e) {
      }
    }
  }
});

// node_modules/ws/lib/receiver.js
var require_receiver = __commonJS({
  "node_modules/ws/lib/receiver.js"(exports2, module2) {
    "use strict";
    var { Writable } = require("stream");
    var PerMessageDeflate = require_permessage_deflate();
    var {
      BINARY_TYPES,
      EMPTY_BUFFER,
      kStatusCode,
      kWebSocket
    } = require_constants();
    var { concat, toArrayBuffer, unmask } = require_buffer_util();
    var { isValidStatusCode, isValidUTF8 } = require_validation();
    var FastBuffer = Buffer[Symbol.species];
    var GET_INFO = 0;
    var GET_PAYLOAD_LENGTH_16 = 1;
    var GET_PAYLOAD_LENGTH_64 = 2;
    var GET_MASK = 3;
    var GET_DATA = 4;
    var INFLATING = 5;
    var DEFER_EVENT = 6;
    var Receiver2 = class extends Writable {
      /**
       * Creates a Receiver instance.
       *
       * @param {Object} [options] Options object
       * @param {Boolean} [options.allowSynchronousEvents=true] Specifies whether
       *     any of the `'message'`, `'ping'`, and `'pong'` events can be emitted
       *     multiple times in the same tick
       * @param {String} [options.binaryType=nodebuffer] The type for binary data
       * @param {Object} [options.extensions] An object containing the negotiated
       *     extensions
       * @param {Boolean} [options.isServer=false] Specifies whether to operate in
       *     client or server mode
       * @param {Number} [options.maxPayload=0] The maximum allowed message length
       * @param {Boolean} [options.skipUTF8Validation=false] Specifies whether or
       *     not to skip UTF-8 validation for text and close messages
       */
      constructor(options = {}) {
        super();
        this._allowSynchronousEvents = options.allowSynchronousEvents !== void 0 ? options.allowSynchronousEvents : true;
        this._binaryType = options.binaryType || BINARY_TYPES[0];
        this._extensions = options.extensions || {};
        this._isServer = !!options.isServer;
        this._maxPayload = options.maxPayload | 0;
        this._skipUTF8Validation = !!options.skipUTF8Validation;
        this[kWebSocket] = void 0;
        this._bufferedBytes = 0;
        this._buffers = [];
        this._compressed = false;
        this._payloadLength = 0;
        this._mask = void 0;
        this._fragmented = 0;
        this._masked = false;
        this._fin = false;
        this._opcode = 0;
        this._totalPayloadLength = 0;
        this._messageLength = 0;
        this._fragments = [];
        this._errored = false;
        this._loop = false;
        this._state = GET_INFO;
      }
      /**
       * Implements `Writable.prototype._write()`.
       *
       * @param {Buffer} chunk The chunk of data to write
       * @param {String} encoding The character encoding of `chunk`
       * @param {Function} cb Callback
       * @private
       */
      _write(chunk, encoding, cb) {
        if (this._opcode === 8 && this._state == GET_INFO) return cb();
        this._bufferedBytes += chunk.length;
        this._buffers.push(chunk);
        this.startLoop(cb);
      }
      /**
       * Consumes `n` bytes from the buffered data.
       *
       * @param {Number} n The number of bytes to consume
       * @return {Buffer} The consumed bytes
       * @private
       */
      consume(n) {
        this._bufferedBytes -= n;
        if (n === this._buffers[0].length) return this._buffers.shift();
        if (n < this._buffers[0].length) {
          const buf = this._buffers[0];
          this._buffers[0] = new FastBuffer(
            buf.buffer,
            buf.byteOffset + n,
            buf.length - n
          );
          return new FastBuffer(buf.buffer, buf.byteOffset, n);
        }
        const dst = Buffer.allocUnsafe(n);
        do {
          const buf = this._buffers[0];
          const offset = dst.length - n;
          if (n >= buf.length) {
            dst.set(this._buffers.shift(), offset);
          } else {
            dst.set(new Uint8Array(buf.buffer, buf.byteOffset, n), offset);
            this._buffers[0] = new FastBuffer(
              buf.buffer,
              buf.byteOffset + n,
              buf.length - n
            );
          }
          n -= buf.length;
        } while (n > 0);
        return dst;
      }
      /**
       * Starts the parsing loop.
       *
       * @param {Function} cb Callback
       * @private
       */
      startLoop(cb) {
        this._loop = true;
        do {
          switch (this._state) {
            case GET_INFO:
              this.getInfo(cb);
              break;
            case GET_PAYLOAD_LENGTH_16:
              this.getPayloadLength16(cb);
              break;
            case GET_PAYLOAD_LENGTH_64:
              this.getPayloadLength64(cb);
              break;
            case GET_MASK:
              this.getMask();
              break;
            case GET_DATA:
              this.getData(cb);
              break;
            case INFLATING:
            case DEFER_EVENT:
              this._loop = false;
              return;
          }
        } while (this._loop);
        if (!this._errored) cb();
      }
      /**
       * Reads the first two bytes of a frame.
       *
       * @param {Function} cb Callback
       * @private
       */
      getInfo(cb) {
        if (this._bufferedBytes < 2) {
          this._loop = false;
          return;
        }
        const buf = this.consume(2);
        if ((buf[0] & 48) !== 0) {
          const error = this.createError(
            RangeError,
            "RSV2 and RSV3 must be clear",
            true,
            1002,
            "WS_ERR_UNEXPECTED_RSV_2_3"
          );
          cb(error);
          return;
        }
        const compressed = (buf[0] & 64) === 64;
        if (compressed && !this._extensions[PerMessageDeflate.extensionName]) {
          const error = this.createError(
            RangeError,
            "RSV1 must be clear",
            true,
            1002,
            "WS_ERR_UNEXPECTED_RSV_1"
          );
          cb(error);
          return;
        }
        this._fin = (buf[0] & 128) === 128;
        this._opcode = buf[0] & 15;
        this._payloadLength = buf[1] & 127;
        if (this._opcode === 0) {
          if (compressed) {
            const error = this.createError(
              RangeError,
              "RSV1 must be clear",
              true,
              1002,
              "WS_ERR_UNEXPECTED_RSV_1"
            );
            cb(error);
            return;
          }
          if (!this._fragmented) {
            const error = this.createError(
              RangeError,
              "invalid opcode 0",
              true,
              1002,
              "WS_ERR_INVALID_OPCODE"
            );
            cb(error);
            return;
          }
          this._opcode = this._fragmented;
        } else if (this._opcode === 1 || this._opcode === 2) {
          if (this._fragmented) {
            const error = this.createError(
              RangeError,
              `invalid opcode ${this._opcode}`,
              true,
              1002,
              "WS_ERR_INVALID_OPCODE"
            );
            cb(error);
            return;
          }
          this._compressed = compressed;
        } else if (this._opcode > 7 && this._opcode < 11) {
          if (!this._fin) {
            const error = this.createError(
              RangeError,
              "FIN must be set",
              true,
              1002,
              "WS_ERR_EXPECTED_FIN"
            );
            cb(error);
            return;
          }
          if (compressed) {
            const error = this.createError(
              RangeError,
              "RSV1 must be clear",
              true,
              1002,
              "WS_ERR_UNEXPECTED_RSV_1"
            );
            cb(error);
            return;
          }
          if (this._payloadLength > 125 || this._opcode === 8 && this._payloadLength === 1) {
            const error = this.createError(
              RangeError,
              `invalid payload length ${this._payloadLength}`,
              true,
              1002,
              "WS_ERR_INVALID_CONTROL_PAYLOAD_LENGTH"
            );
            cb(error);
            return;
          }
        } else {
          const error = this.createError(
            RangeError,
            `invalid opcode ${this._opcode}`,
            true,
            1002,
            "WS_ERR_INVALID_OPCODE"
          );
          cb(error);
          return;
        }
        if (!this._fin && !this._fragmented) this._fragmented = this._opcode;
        this._masked = (buf[1] & 128) === 128;
        if (this._isServer) {
          if (!this._masked) {
            const error = this.createError(
              RangeError,
              "MASK must be set",
              true,
              1002,
              "WS_ERR_EXPECTED_MASK"
            );
            cb(error);
            return;
          }
        } else if (this._masked) {
          const error = this.createError(
            RangeError,
            "MASK must be clear",
            true,
            1002,
            "WS_ERR_UNEXPECTED_MASK"
          );
          cb(error);
          return;
        }
        if (this._payloadLength === 126) this._state = GET_PAYLOAD_LENGTH_16;
        else if (this._payloadLength === 127) this._state = GET_PAYLOAD_LENGTH_64;
        else this.haveLength(cb);
      }
      /**
       * Gets extended payload length (7+16).
       *
       * @param {Function} cb Callback
       * @private
       */
      getPayloadLength16(cb) {
        if (this._bufferedBytes < 2) {
          this._loop = false;
          return;
        }
        this._payloadLength = this.consume(2).readUInt16BE(0);
        this.haveLength(cb);
      }
      /**
       * Gets extended payload length (7+64).
       *
       * @param {Function} cb Callback
       * @private
       */
      getPayloadLength64(cb) {
        if (this._bufferedBytes < 8) {
          this._loop = false;
          return;
        }
        const buf = this.consume(8);
        const num = buf.readUInt32BE(0);
        if (num > Math.pow(2, 53 - 32) - 1) {
          const error = this.createError(
            RangeError,
            "Unsupported WebSocket frame: payload length > 2^53 - 1",
            false,
            1009,
            "WS_ERR_UNSUPPORTED_DATA_PAYLOAD_LENGTH"
          );
          cb(error);
          return;
        }
        this._payloadLength = num * Math.pow(2, 32) + buf.readUInt32BE(4);
        this.haveLength(cb);
      }
      /**
       * Payload length has been read.
       *
       * @param {Function} cb Callback
       * @private
       */
      haveLength(cb) {
        if (this._payloadLength && this._opcode < 8) {
          this._totalPayloadLength += this._payloadLength;
          if (this._totalPayloadLength > this._maxPayload && this._maxPayload > 0) {
            const error = this.createError(
              RangeError,
              "Max payload size exceeded",
              false,
              1009,
              "WS_ERR_UNSUPPORTED_MESSAGE_LENGTH"
            );
            cb(error);
            return;
          }
        }
        if (this._masked) this._state = GET_MASK;
        else this._state = GET_DATA;
      }
      /**
       * Reads mask bytes.
       *
       * @private
       */
      getMask() {
        if (this._bufferedBytes < 4) {
          this._loop = false;
          return;
        }
        this._mask = this.consume(4);
        this._state = GET_DATA;
      }
      /**
       * Reads data bytes.
       *
       * @param {Function} cb Callback
       * @private
       */
      getData(cb) {
        let data = EMPTY_BUFFER;
        if (this._payloadLength) {
          if (this._bufferedBytes < this._payloadLength) {
            this._loop = false;
            return;
          }
          data = this.consume(this._payloadLength);
          if (this._masked && (this._mask[0] | this._mask[1] | this._mask[2] | this._mask[3]) !== 0) {
            unmask(data, this._mask);
          }
        }
        if (this._opcode > 7) {
          this.controlMessage(data, cb);
          return;
        }
        if (this._compressed) {
          this._state = INFLATING;
          this.decompress(data, cb);
          return;
        }
        if (data.length) {
          this._messageLength = this._totalPayloadLength;
          this._fragments.push(data);
        }
        this.dataMessage(cb);
      }
      /**
       * Decompresses data.
       *
       * @param {Buffer} data Compressed data
       * @param {Function} cb Callback
       * @private
       */
      decompress(data, cb) {
        const perMessageDeflate = this._extensions[PerMessageDeflate.extensionName];
        perMessageDeflate.decompress(data, this._fin, (err, buf) => {
          if (err) return cb(err);
          if (buf.length) {
            this._messageLength += buf.length;
            if (this._messageLength > this._maxPayload && this._maxPayload > 0) {
              const error = this.createError(
                RangeError,
                "Max payload size exceeded",
                false,
                1009,
                "WS_ERR_UNSUPPORTED_MESSAGE_LENGTH"
              );
              cb(error);
              return;
            }
            this._fragments.push(buf);
          }
          this.dataMessage(cb);
          if (this._state === GET_INFO) this.startLoop(cb);
        });
      }
      /**
       * Handles a data message.
       *
       * @param {Function} cb Callback
       * @private
       */
      dataMessage(cb) {
        if (!this._fin) {
          this._state = GET_INFO;
          return;
        }
        const messageLength = this._messageLength;
        const fragments = this._fragments;
        this._totalPayloadLength = 0;
        this._messageLength = 0;
        this._fragmented = 0;
        this._fragments = [];
        if (this._opcode === 2) {
          let data;
          if (this._binaryType === "nodebuffer") {
            data = concat(fragments, messageLength);
          } else if (this._binaryType === "arraybuffer") {
            data = toArrayBuffer(concat(fragments, messageLength));
          } else if (this._binaryType === "blob") {
            data = new Blob(fragments);
          } else {
            data = fragments;
          }
          if (this._allowSynchronousEvents) {
            this.emit("message", data, true);
            this._state = GET_INFO;
          } else {
            this._state = DEFER_EVENT;
            setImmediate(() => {
              this.emit("message", data, true);
              this._state = GET_INFO;
              this.startLoop(cb);
            });
          }
        } else {
          const buf = concat(fragments, messageLength);
          if (!this._skipUTF8Validation && !isValidUTF8(buf)) {
            const error = this.createError(
              Error,
              "invalid UTF-8 sequence",
              true,
              1007,
              "WS_ERR_INVALID_UTF8"
            );
            cb(error);
            return;
          }
          if (this._state === INFLATING || this._allowSynchronousEvents) {
            this.emit("message", buf, false);
            this._state = GET_INFO;
          } else {
            this._state = DEFER_EVENT;
            setImmediate(() => {
              this.emit("message", buf, false);
              this._state = GET_INFO;
              this.startLoop(cb);
            });
          }
        }
      }
      /**
       * Handles a control message.
       *
       * @param {Buffer} data Data to handle
       * @return {(Error|RangeError|undefined)} A possible error
       * @private
       */
      controlMessage(data, cb) {
        if (this._opcode === 8) {
          if (data.length === 0) {
            this._loop = false;
            this.emit("conclude", 1005, EMPTY_BUFFER);
            this.end();
          } else {
            const code = data.readUInt16BE(0);
            if (!isValidStatusCode(code)) {
              const error = this.createError(
                RangeError,
                `invalid status code ${code}`,
                true,
                1002,
                "WS_ERR_INVALID_CLOSE_CODE"
              );
              cb(error);
              return;
            }
            const buf = new FastBuffer(
              data.buffer,
              data.byteOffset + 2,
              data.length - 2
            );
            if (!this._skipUTF8Validation && !isValidUTF8(buf)) {
              const error = this.createError(
                Error,
                "invalid UTF-8 sequence",
                true,
                1007,
                "WS_ERR_INVALID_UTF8"
              );
              cb(error);
              return;
            }
            this._loop = false;
            this.emit("conclude", code, buf);
            this.end();
          }
          this._state = GET_INFO;
          return;
        }
        if (this._allowSynchronousEvents) {
          this.emit(this._opcode === 9 ? "ping" : "pong", data);
          this._state = GET_INFO;
        } else {
          this._state = DEFER_EVENT;
          setImmediate(() => {
            this.emit(this._opcode === 9 ? "ping" : "pong", data);
            this._state = GET_INFO;
            this.startLoop(cb);
          });
        }
      }
      /**
       * Builds an error object.
       *
       * @param {function(new:Error|RangeError)} ErrorCtor The error constructor
       * @param {String} message The error message
       * @param {Boolean} prefix Specifies whether or not to add a default prefix to
       *     `message`
       * @param {Number} statusCode The status code
       * @param {String} errorCode The exposed error code
       * @return {(Error|RangeError)} The error
       * @private
       */
      createError(ErrorCtor, message, prefix, statusCode, errorCode) {
        this._loop = false;
        this._errored = true;
        const err = new ErrorCtor(
          prefix ? `Invalid WebSocket frame: ${message}` : message
        );
        Error.captureStackTrace(err, this.createError);
        err.code = errorCode;
        err[kStatusCode] = statusCode;
        return err;
      }
    };
    module2.exports = Receiver2;
  }
});

// node_modules/ws/lib/sender.js
var require_sender = __commonJS({
  "node_modules/ws/lib/sender.js"(exports2, module2) {
    "use strict";
    var { Duplex } = require("stream");
    var { randomFillSync } = require("crypto");
    var PerMessageDeflate = require_permessage_deflate();
    var { EMPTY_BUFFER, kWebSocket, NOOP } = require_constants();
    var { isBlob, isValidStatusCode } = require_validation();
    var { mask: applyMask, toBuffer } = require_buffer_util();
    var kByteLength = /* @__PURE__ */ Symbol("kByteLength");
    var maskBuffer = Buffer.alloc(4);
    var RANDOM_POOL_SIZE = 8 * 1024;
    var randomPool;
    var randomPoolPointer = RANDOM_POOL_SIZE;
    var DEFAULT = 0;
    var DEFLATING = 1;
    var GET_BLOB_DATA = 2;
    var Sender2 = class _Sender {
      /**
       * Creates a Sender instance.
       *
       * @param {Duplex} socket The connection socket
       * @param {Object} [extensions] An object containing the negotiated extensions
       * @param {Function} [generateMask] The function used to generate the masking
       *     key
       */
      constructor(socket, extensions, generateMask) {
        this._extensions = extensions || {};
        if (generateMask) {
          this._generateMask = generateMask;
          this._maskBuffer = Buffer.alloc(4);
        }
        this._socket = socket;
        this._firstFragment = true;
        this._compress = false;
        this._bufferedBytes = 0;
        this._queue = [];
        this._state = DEFAULT;
        this.onerror = NOOP;
        this[kWebSocket] = void 0;
      }
      /**
       * Frames a piece of data according to the HyBi WebSocket protocol.
       *
       * @param {(Buffer|String)} data The data to frame
       * @param {Object} options Options object
       * @param {Boolean} [options.fin=false] Specifies whether or not to set the
       *     FIN bit
       * @param {Function} [options.generateMask] The function used to generate the
       *     masking key
       * @param {Boolean} [options.mask=false] Specifies whether or not to mask
       *     `data`
       * @param {Buffer} [options.maskBuffer] The buffer used to store the masking
       *     key
       * @param {Number} options.opcode The opcode
       * @param {Boolean} [options.readOnly=false] Specifies whether `data` can be
       *     modified
       * @param {Boolean} [options.rsv1=false] Specifies whether or not to set the
       *     RSV1 bit
       * @return {(Buffer|String)[]} The framed data
       * @public
       */
      static frame(data, options) {
        let mask;
        let merge = false;
        let offset = 2;
        let skipMasking = false;
        if (options.mask) {
          mask = options.maskBuffer || maskBuffer;
          if (options.generateMask) {
            options.generateMask(mask);
          } else {
            if (randomPoolPointer === RANDOM_POOL_SIZE) {
              if (randomPool === void 0) {
                randomPool = Buffer.alloc(RANDOM_POOL_SIZE);
              }
              randomFillSync(randomPool, 0, RANDOM_POOL_SIZE);
              randomPoolPointer = 0;
            }
            mask[0] = randomPool[randomPoolPointer++];
            mask[1] = randomPool[randomPoolPointer++];
            mask[2] = randomPool[randomPoolPointer++];
            mask[3] = randomPool[randomPoolPointer++];
          }
          skipMasking = (mask[0] | mask[1] | mask[2] | mask[3]) === 0;
          offset = 6;
        }
        let dataLength;
        if (typeof data === "string") {
          if ((!options.mask || skipMasking) && options[kByteLength] !== void 0) {
            dataLength = options[kByteLength];
          } else {
            data = Buffer.from(data);
            dataLength = data.length;
          }
        } else {
          dataLength = data.length;
          merge = options.mask && options.readOnly && !skipMasking;
        }
        let payloadLength = dataLength;
        if (dataLength >= 65536) {
          offset += 8;
          payloadLength = 127;
        } else if (dataLength > 125) {
          offset += 2;
          payloadLength = 126;
        }
        const target = Buffer.allocUnsafe(merge ? dataLength + offset : offset);
        target[0] = options.fin ? options.opcode | 128 : options.opcode;
        if (options.rsv1) target[0] |= 64;
        target[1] = payloadLength;
        if (payloadLength === 126) {
          target.writeUInt16BE(dataLength, 2);
        } else if (payloadLength === 127) {
          target[2] = target[3] = 0;
          target.writeUIntBE(dataLength, 4, 6);
        }
        if (!options.mask) return [target, data];
        target[1] |= 128;
        target[offset - 4] = mask[0];
        target[offset - 3] = mask[1];
        target[offset - 2] = mask[2];
        target[offset - 1] = mask[3];
        if (skipMasking) return [target, data];
        if (merge) {
          applyMask(data, mask, target, offset, dataLength);
          return [target];
        }
        applyMask(data, mask, data, 0, dataLength);
        return [target, data];
      }
      /**
       * Sends a close message to the other peer.
       *
       * @param {Number} [code] The status code component of the body
       * @param {(String|Buffer)} [data] The message component of the body
       * @param {Boolean} [mask=false] Specifies whether or not to mask the message
       * @param {Function} [cb] Callback
       * @public
       */
      close(code, data, mask, cb) {
        let buf;
        if (code === void 0) {
          buf = EMPTY_BUFFER;
        } else if (typeof code !== "number" || !isValidStatusCode(code)) {
          throw new TypeError("First argument must be a valid error code number");
        } else if (data === void 0 || !data.length) {
          buf = Buffer.allocUnsafe(2);
          buf.writeUInt16BE(code, 0);
        } else {
          const length = Buffer.byteLength(data);
          if (length > 123) {
            throw new RangeError("The message must not be greater than 123 bytes");
          }
          buf = Buffer.allocUnsafe(2 + length);
          buf.writeUInt16BE(code, 0);
          if (typeof data === "string") {
            buf.write(data, 2);
          } else {
            buf.set(data, 2);
          }
        }
        const options = {
          [kByteLength]: buf.length,
          fin: true,
          generateMask: this._generateMask,
          mask,
          maskBuffer: this._maskBuffer,
          opcode: 8,
          readOnly: false,
          rsv1: false
        };
        if (this._state !== DEFAULT) {
          this.enqueue([this.dispatch, buf, false, options, cb]);
        } else {
          this.sendFrame(_Sender.frame(buf, options), cb);
        }
      }
      /**
       * Sends a ping message to the other peer.
       *
       * @param {*} data The message to send
       * @param {Boolean} [mask=false] Specifies whether or not to mask `data`
       * @param {Function} [cb] Callback
       * @public
       */
      ping(data, mask, cb) {
        let byteLength;
        let readOnly;
        if (typeof data === "string") {
          byteLength = Buffer.byteLength(data);
          readOnly = false;
        } else if (isBlob(data)) {
          byteLength = data.size;
          readOnly = false;
        } else {
          data = toBuffer(data);
          byteLength = data.length;
          readOnly = toBuffer.readOnly;
        }
        if (byteLength > 125) {
          throw new RangeError("The data size must not be greater than 125 bytes");
        }
        const options = {
          [kByteLength]: byteLength,
          fin: true,
          generateMask: this._generateMask,
          mask,
          maskBuffer: this._maskBuffer,
          opcode: 9,
          readOnly,
          rsv1: false
        };
        if (isBlob(data)) {
          if (this._state !== DEFAULT) {
            this.enqueue([this.getBlobData, data, false, options, cb]);
          } else {
            this.getBlobData(data, false, options, cb);
          }
        } else if (this._state !== DEFAULT) {
          this.enqueue([this.dispatch, data, false, options, cb]);
        } else {
          this.sendFrame(_Sender.frame(data, options), cb);
        }
      }
      /**
       * Sends a pong message to the other peer.
       *
       * @param {*} data The message to send
       * @param {Boolean} [mask=false] Specifies whether or not to mask `data`
       * @param {Function} [cb] Callback
       * @public
       */
      pong(data, mask, cb) {
        let byteLength;
        let readOnly;
        if (typeof data === "string") {
          byteLength = Buffer.byteLength(data);
          readOnly = false;
        } else if (isBlob(data)) {
          byteLength = data.size;
          readOnly = false;
        } else {
          data = toBuffer(data);
          byteLength = data.length;
          readOnly = toBuffer.readOnly;
        }
        if (byteLength > 125) {
          throw new RangeError("The data size must not be greater than 125 bytes");
        }
        const options = {
          [kByteLength]: byteLength,
          fin: true,
          generateMask: this._generateMask,
          mask,
          maskBuffer: this._maskBuffer,
          opcode: 10,
          readOnly,
          rsv1: false
        };
        if (isBlob(data)) {
          if (this._state !== DEFAULT) {
            this.enqueue([this.getBlobData, data, false, options, cb]);
          } else {
            this.getBlobData(data, false, options, cb);
          }
        } else if (this._state !== DEFAULT) {
          this.enqueue([this.dispatch, data, false, options, cb]);
        } else {
          this.sendFrame(_Sender.frame(data, options), cb);
        }
      }
      /**
       * Sends a data message to the other peer.
       *
       * @param {*} data The message to send
       * @param {Object} options Options object
       * @param {Boolean} [options.binary=false] Specifies whether `data` is binary
       *     or text
       * @param {Boolean} [options.compress=false] Specifies whether or not to
       *     compress `data`
       * @param {Boolean} [options.fin=false] Specifies whether the fragment is the
       *     last one
       * @param {Boolean} [options.mask=false] Specifies whether or not to mask
       *     `data`
       * @param {Function} [cb] Callback
       * @public
       */
      send(data, options, cb) {
        const perMessageDeflate = this._extensions[PerMessageDeflate.extensionName];
        let opcode = options.binary ? 2 : 1;
        let rsv1 = options.compress;
        let byteLength;
        let readOnly;
        if (typeof data === "string") {
          byteLength = Buffer.byteLength(data);
          readOnly = false;
        } else if (isBlob(data)) {
          byteLength = data.size;
          readOnly = false;
        } else {
          data = toBuffer(data);
          byteLength = data.length;
          readOnly = toBuffer.readOnly;
        }
        if (this._firstFragment) {
          this._firstFragment = false;
          if (rsv1 && perMessageDeflate && perMessageDeflate.params[perMessageDeflate._isServer ? "server_no_context_takeover" : "client_no_context_takeover"]) {
            rsv1 = byteLength >= perMessageDeflate._threshold;
          }
          this._compress = rsv1;
        } else {
          rsv1 = false;
          opcode = 0;
        }
        if (options.fin) this._firstFragment = true;
        const opts = {
          [kByteLength]: byteLength,
          fin: options.fin,
          generateMask: this._generateMask,
          mask: options.mask,
          maskBuffer: this._maskBuffer,
          opcode,
          readOnly,
          rsv1
        };
        if (isBlob(data)) {
          if (this._state !== DEFAULT) {
            this.enqueue([this.getBlobData, data, this._compress, opts, cb]);
          } else {
            this.getBlobData(data, this._compress, opts, cb);
          }
        } else if (this._state !== DEFAULT) {
          this.enqueue([this.dispatch, data, this._compress, opts, cb]);
        } else {
          this.dispatch(data, this._compress, opts, cb);
        }
      }
      /**
       * Gets the contents of a blob as binary data.
       *
       * @param {Blob} blob The blob
       * @param {Boolean} [compress=false] Specifies whether or not to compress
       *     the data
       * @param {Object} options Options object
       * @param {Boolean} [options.fin=false] Specifies whether or not to set the
       *     FIN bit
       * @param {Function} [options.generateMask] The function used to generate the
       *     masking key
       * @param {Boolean} [options.mask=false] Specifies whether or not to mask
       *     `data`
       * @param {Buffer} [options.maskBuffer] The buffer used to store the masking
       *     key
       * @param {Number} options.opcode The opcode
       * @param {Boolean} [options.readOnly=false] Specifies whether `data` can be
       *     modified
       * @param {Boolean} [options.rsv1=false] Specifies whether or not to set the
       *     RSV1 bit
       * @param {Function} [cb] Callback
       * @private
       */
      getBlobData(blob, compress, options, cb) {
        this._bufferedBytes += options[kByteLength];
        this._state = GET_BLOB_DATA;
        blob.arrayBuffer().then((arrayBuffer) => {
          if (this._socket.destroyed) {
            const err = new Error(
              "The socket was closed while the blob was being read"
            );
            process.nextTick(callCallbacks, this, err, cb);
            return;
          }
          this._bufferedBytes -= options[kByteLength];
          const data = toBuffer(arrayBuffer);
          if (!compress) {
            this._state = DEFAULT;
            this.sendFrame(_Sender.frame(data, options), cb);
            this.dequeue();
          } else {
            this.dispatch(data, compress, options, cb);
          }
        }).catch((err) => {
          process.nextTick(onError, this, err, cb);
        });
      }
      /**
       * Dispatches a message.
       *
       * @param {(Buffer|String)} data The message to send
       * @param {Boolean} [compress=false] Specifies whether or not to compress
       *     `data`
       * @param {Object} options Options object
       * @param {Boolean} [options.fin=false] Specifies whether or not to set the
       *     FIN bit
       * @param {Function} [options.generateMask] The function used to generate the
       *     masking key
       * @param {Boolean} [options.mask=false] Specifies whether or not to mask
       *     `data`
       * @param {Buffer} [options.maskBuffer] The buffer used to store the masking
       *     key
       * @param {Number} options.opcode The opcode
       * @param {Boolean} [options.readOnly=false] Specifies whether `data` can be
       *     modified
       * @param {Boolean} [options.rsv1=false] Specifies whether or not to set the
       *     RSV1 bit
       * @param {Function} [cb] Callback
       * @private
       */
      dispatch(data, compress, options, cb) {
        if (!compress) {
          this.sendFrame(_Sender.frame(data, options), cb);
          return;
        }
        const perMessageDeflate = this._extensions[PerMessageDeflate.extensionName];
        this._bufferedBytes += options[kByteLength];
        this._state = DEFLATING;
        perMessageDeflate.compress(data, options.fin, (_, buf) => {
          if (this._socket.destroyed) {
            const err = new Error(
              "The socket was closed while data was being compressed"
            );
            callCallbacks(this, err, cb);
            return;
          }
          this._bufferedBytes -= options[kByteLength];
          this._state = DEFAULT;
          options.readOnly = false;
          this.sendFrame(_Sender.frame(buf, options), cb);
          this.dequeue();
        });
      }
      /**
       * Executes queued send operations.
       *
       * @private
       */
      dequeue() {
        while (this._state === DEFAULT && this._queue.length) {
          const params = this._queue.shift();
          this._bufferedBytes -= params[3][kByteLength];
          Reflect.apply(params[0], this, params.slice(1));
        }
      }
      /**
       * Enqueues a send operation.
       *
       * @param {Array} params Send operation parameters.
       * @private
       */
      enqueue(params) {
        this._bufferedBytes += params[3][kByteLength];
        this._queue.push(params);
      }
      /**
       * Sends a frame.
       *
       * @param {(Buffer | String)[]} list The frame to send
       * @param {Function} [cb] Callback
       * @private
       */
      sendFrame(list, cb) {
        if (list.length === 2) {
          this._socket.cork();
          this._socket.write(list[0]);
          this._socket.write(list[1], cb);
          this._socket.uncork();
        } else {
          this._socket.write(list[0], cb);
        }
      }
    };
    module2.exports = Sender2;
    function callCallbacks(sender, err, cb) {
      if (typeof cb === "function") cb(err);
      for (let i = 0; i < sender._queue.length; i++) {
        const params = sender._queue[i];
        const callback = params[params.length - 1];
        if (typeof callback === "function") callback(err);
      }
    }
    function onError(sender, err, cb) {
      callCallbacks(sender, err, cb);
      sender.onerror(err);
    }
  }
});

// node_modules/ws/lib/event-target.js
var require_event_target = __commonJS({
  "node_modules/ws/lib/event-target.js"(exports2, module2) {
    "use strict";
    var { kForOnEventAttribute, kListener } = require_constants();
    var kCode = /* @__PURE__ */ Symbol("kCode");
    var kData = /* @__PURE__ */ Symbol("kData");
    var kError = /* @__PURE__ */ Symbol("kError");
    var kMessage = /* @__PURE__ */ Symbol("kMessage");
    var kReason = /* @__PURE__ */ Symbol("kReason");
    var kTarget = /* @__PURE__ */ Symbol("kTarget");
    var kType = /* @__PURE__ */ Symbol("kType");
    var kWasClean = /* @__PURE__ */ Symbol("kWasClean");
    var Event = class {
      /**
       * Create a new `Event`.
       *
       * @param {String} type The name of the event
       * @throws {TypeError} If the `type` argument is not specified
       */
      constructor(type) {
        this[kTarget] = null;
        this[kType] = type;
      }
      /**
       * @type {*}
       */
      get target() {
        return this[kTarget];
      }
      /**
       * @type {String}
       */
      get type() {
        return this[kType];
      }
    };
    Object.defineProperty(Event.prototype, "target", { enumerable: true });
    Object.defineProperty(Event.prototype, "type", { enumerable: true });
    var CloseEvent = class extends Event {
      /**
       * Create a new `CloseEvent`.
       *
       * @param {String} type The name of the event
       * @param {Object} [options] A dictionary object that allows for setting
       *     attributes via object members of the same name
       * @param {Number} [options.code=0] The status code explaining why the
       *     connection was closed
       * @param {String} [options.reason=''] A human-readable string explaining why
       *     the connection was closed
       * @param {Boolean} [options.wasClean=false] Indicates whether or not the
       *     connection was cleanly closed
       */
      constructor(type, options = {}) {
        super(type);
        this[kCode] = options.code === void 0 ? 0 : options.code;
        this[kReason] = options.reason === void 0 ? "" : options.reason;
        this[kWasClean] = options.wasClean === void 0 ? false : options.wasClean;
      }
      /**
       * @type {Number}
       */
      get code() {
        return this[kCode];
      }
      /**
       * @type {String}
       */
      get reason() {
        return this[kReason];
      }
      /**
       * @type {Boolean}
       */
      get wasClean() {
        return this[kWasClean];
      }
    };
    Object.defineProperty(CloseEvent.prototype, "code", { enumerable: true });
    Object.defineProperty(CloseEvent.prototype, "reason", { enumerable: true });
    Object.defineProperty(CloseEvent.prototype, "wasClean", { enumerable: true });
    var ErrorEvent = class extends Event {
      /**
       * Create a new `ErrorEvent`.
       *
       * @param {String} type The name of the event
       * @param {Object} [options] A dictionary object that allows for setting
       *     attributes via object members of the same name
       * @param {*} [options.error=null] The error that generated this event
       * @param {String} [options.message=''] The error message
       */
      constructor(type, options = {}) {
        super(type);
        this[kError] = options.error === void 0 ? null : options.error;
        this[kMessage] = options.message === void 0 ? "" : options.message;
      }
      /**
       * @type {*}
       */
      get error() {
        return this[kError];
      }
      /**
       * @type {String}
       */
      get message() {
        return this[kMessage];
      }
    };
    Object.defineProperty(ErrorEvent.prototype, "error", { enumerable: true });
    Object.defineProperty(ErrorEvent.prototype, "message", { enumerable: true });
    var MessageEvent = class extends Event {
      /**
       * Create a new `MessageEvent`.
       *
       * @param {String} type The name of the event
       * @param {Object} [options] A dictionary object that allows for setting
       *     attributes via object members of the same name
       * @param {*} [options.data=null] The message content
       */
      constructor(type, options = {}) {
        super(type);
        this[kData] = options.data === void 0 ? null : options.data;
      }
      /**
       * @type {*}
       */
      get data() {
        return this[kData];
      }
    };
    Object.defineProperty(MessageEvent.prototype, "data", { enumerable: true });
    var EventTarget = {
      /**
       * Register an event listener.
       *
       * @param {String} type A string representing the event type to listen for
       * @param {(Function|Object)} handler The listener to add
       * @param {Object} [options] An options object specifies characteristics about
       *     the event listener
       * @param {Boolean} [options.once=false] A `Boolean` indicating that the
       *     listener should be invoked at most once after being added. If `true`,
       *     the listener would be automatically removed when invoked.
       * @public
       */
      addEventListener(type, handler, options = {}) {
        for (const listener of this.listeners(type)) {
          if (!options[kForOnEventAttribute] && listener[kListener] === handler && !listener[kForOnEventAttribute]) {
            return;
          }
        }
        let wrapper;
        if (type === "message") {
          wrapper = function onMessage(data, isBinary) {
            const event = new MessageEvent("message", {
              data: isBinary ? data : data.toString()
            });
            event[kTarget] = this;
            callListener(handler, this, event);
          };
        } else if (type === "close") {
          wrapper = function onClose(code, message) {
            const event = new CloseEvent("close", {
              code,
              reason: message.toString(),
              wasClean: this._closeFrameReceived && this._closeFrameSent
            });
            event[kTarget] = this;
            callListener(handler, this, event);
          };
        } else if (type === "error") {
          wrapper = function onError(error) {
            const event = new ErrorEvent("error", {
              error,
              message: error.message
            });
            event[kTarget] = this;
            callListener(handler, this, event);
          };
        } else if (type === "open") {
          wrapper = function onOpen() {
            const event = new Event("open");
            event[kTarget] = this;
            callListener(handler, this, event);
          };
        } else {
          return;
        }
        wrapper[kForOnEventAttribute] = !!options[kForOnEventAttribute];
        wrapper[kListener] = handler;
        if (options.once) {
          this.once(type, wrapper);
        } else {
          this.on(type, wrapper);
        }
      },
      /**
       * Remove an event listener.
       *
       * @param {String} type A string representing the event type to remove
       * @param {(Function|Object)} handler The listener to remove
       * @public
       */
      removeEventListener(type, handler) {
        for (const listener of this.listeners(type)) {
          if (listener[kListener] === handler && !listener[kForOnEventAttribute]) {
            this.removeListener(type, listener);
            break;
          }
        }
      }
    };
    module2.exports = {
      CloseEvent,
      ErrorEvent,
      Event,
      EventTarget,
      MessageEvent
    };
    function callListener(listener, thisArg, event) {
      if (typeof listener === "object" && listener.handleEvent) {
        listener.handleEvent.call(listener, event);
      } else {
        listener.call(thisArg, event);
      }
    }
  }
});

// node_modules/ws/lib/extension.js
var require_extension = __commonJS({
  "node_modules/ws/lib/extension.js"(exports2, module2) {
    "use strict";
    var { tokenChars } = require_validation();
    function push(dest, name, elem) {
      if (dest[name] === void 0) dest[name] = [elem];
      else dest[name].push(elem);
    }
    function parse(header) {
      const offers = /* @__PURE__ */ Object.create(null);
      let params = /* @__PURE__ */ Object.create(null);
      let mustUnescape = false;
      let isEscaping = false;
      let inQuotes = false;
      let extensionName;
      let paramName;
      let start = -1;
      let code = -1;
      let end = -1;
      let i = 0;
      for (; i < header.length; i++) {
        code = header.charCodeAt(i);
        if (extensionName === void 0) {
          if (end === -1 && tokenChars[code] === 1) {
            if (start === -1) start = i;
          } else if (i !== 0 && (code === 32 || code === 9)) {
            if (end === -1 && start !== -1) end = i;
          } else if (code === 59 || code === 44) {
            if (start === -1) {
              throw new SyntaxError(`Unexpected character at index ${i}`);
            }
            if (end === -1) end = i;
            const name = header.slice(start, end);
            if (code === 44) {
              push(offers, name, params);
              params = /* @__PURE__ */ Object.create(null);
            } else {
              extensionName = name;
            }
            start = end = -1;
          } else {
            throw new SyntaxError(`Unexpected character at index ${i}`);
          }
        } else if (paramName === void 0) {
          if (end === -1 && tokenChars[code] === 1) {
            if (start === -1) start = i;
          } else if (code === 32 || code === 9) {
            if (end === -1 && start !== -1) end = i;
          } else if (code === 59 || code === 44) {
            if (start === -1) {
              throw new SyntaxError(`Unexpected character at index ${i}`);
            }
            if (end === -1) end = i;
            push(params, header.slice(start, end), true);
            if (code === 44) {
              push(offers, extensionName, params);
              params = /* @__PURE__ */ Object.create(null);
              extensionName = void 0;
            }
            start = end = -1;
          } else if (code === 61 && start !== -1 && end === -1) {
            paramName = header.slice(start, i);
            start = end = -1;
          } else {
            throw new SyntaxError(`Unexpected character at index ${i}`);
          }
        } else {
          if (isEscaping) {
            if (tokenChars[code] !== 1) {
              throw new SyntaxError(`Unexpected character at index ${i}`);
            }
            if (start === -1) start = i;
            else if (!mustUnescape) mustUnescape = true;
            isEscaping = false;
          } else if (inQuotes) {
            if (tokenChars[code] === 1) {
              if (start === -1) start = i;
            } else if (code === 34 && start !== -1) {
              inQuotes = false;
              end = i;
            } else if (code === 92) {
              isEscaping = true;
            } else {
              throw new SyntaxError(`Unexpected character at index ${i}`);
            }
          } else if (code === 34 && header.charCodeAt(i - 1) === 61) {
            inQuotes = true;
          } else if (end === -1 && tokenChars[code] === 1) {
            if (start === -1) start = i;
          } else if (start !== -1 && (code === 32 || code === 9)) {
            if (end === -1) end = i;
          } else if (code === 59 || code === 44) {
            if (start === -1) {
              throw new SyntaxError(`Unexpected character at index ${i}`);
            }
            if (end === -1) end = i;
            let value = header.slice(start, end);
            if (mustUnescape) {
              value = value.replace(/\\/g, "");
              mustUnescape = false;
            }
            push(params, paramName, value);
            if (code === 44) {
              push(offers, extensionName, params);
              params = /* @__PURE__ */ Object.create(null);
              extensionName = void 0;
            }
            paramName = void 0;
            start = end = -1;
          } else {
            throw new SyntaxError(`Unexpected character at index ${i}`);
          }
        }
      }
      if (start === -1 || inQuotes || code === 32 || code === 9) {
        throw new SyntaxError("Unexpected end of input");
      }
      if (end === -1) end = i;
      const token = header.slice(start, end);
      if (extensionName === void 0) {
        push(offers, token, params);
      } else {
        if (paramName === void 0) {
          push(params, token, true);
        } else if (mustUnescape) {
          push(params, paramName, token.replace(/\\/g, ""));
        } else {
          push(params, paramName, token);
        }
        push(offers, extensionName, params);
      }
      return offers;
    }
    function format(extensions) {
      return Object.keys(extensions).map((extension) => {
        let configurations = extensions[extension];
        if (!Array.isArray(configurations)) configurations = [configurations];
        return configurations.map((params) => {
          return [extension].concat(
            Object.keys(params).map((k) => {
              let values = params[k];
              if (!Array.isArray(values)) values = [values];
              return values.map((v) => v === true ? k : `${k}=${v}`).join("; ");
            })
          ).join("; ");
        }).join(", ");
      }).join(", ");
    }
    module2.exports = { format, parse };
  }
});

// node_modules/ws/lib/websocket.js
var require_websocket = __commonJS({
  "node_modules/ws/lib/websocket.js"(exports2, module2) {
    "use strict";
    var EventEmitter2 = require("events");
    var https = require("https");
    var http = require("http");
    var net = require("net");
    var tls = require("tls");
    var { randomBytes, createHash } = require("crypto");
    var { Duplex, Readable } = require("stream");
    var { URL } = require("url");
    var PerMessageDeflate = require_permessage_deflate();
    var Receiver2 = require_receiver();
    var Sender2 = require_sender();
    var { isBlob } = require_validation();
    var {
      BINARY_TYPES,
      EMPTY_BUFFER,
      GUID,
      kForOnEventAttribute,
      kListener,
      kStatusCode,
      kWebSocket,
      NOOP
    } = require_constants();
    var {
      EventTarget: { addEventListener, removeEventListener }
    } = require_event_target();
    var { format, parse } = require_extension();
    var { toBuffer } = require_buffer_util();
    var closeTimeout = 30 * 1e3;
    var kAborted = /* @__PURE__ */ Symbol("kAborted");
    var protocolVersions = [8, 13];
    var readyStates = ["CONNECTING", "OPEN", "CLOSING", "CLOSED"];
    var subprotocolRegex = /^[!#$%&'*+\-.0-9A-Z^_`|a-z~]+$/;
    var WebSocket2 = class _WebSocket extends EventEmitter2 {
      /**
       * Create a new `WebSocket`.
       *
       * @param {(String|URL)} address The URL to which to connect
       * @param {(String|String[])} [protocols] The subprotocols
       * @param {Object} [options] Connection options
       */
      constructor(address, protocols, options) {
        super();
        this._binaryType = BINARY_TYPES[0];
        this._closeCode = 1006;
        this._closeFrameReceived = false;
        this._closeFrameSent = false;
        this._closeMessage = EMPTY_BUFFER;
        this._closeTimer = null;
        this._errorEmitted = false;
        this._extensions = {};
        this._paused = false;
        this._protocol = "";
        this._readyState = _WebSocket.CONNECTING;
        this._receiver = null;
        this._sender = null;
        this._socket = null;
        if (address !== null) {
          this._bufferedAmount = 0;
          this._isServer = false;
          this._redirects = 0;
          if (protocols === void 0) {
            protocols = [];
          } else if (!Array.isArray(protocols)) {
            if (typeof protocols === "object" && protocols !== null) {
              options = protocols;
              protocols = [];
            } else {
              protocols = [protocols];
            }
          }
          initAsClient(this, address, protocols, options);
        } else {
          this._autoPong = options.autoPong;
          this._isServer = true;
        }
      }
      /**
       * For historical reasons, the custom "nodebuffer" type is used by the default
       * instead of "blob".
       *
       * @type {String}
       */
      get binaryType() {
        return this._binaryType;
      }
      set binaryType(type) {
        if (!BINARY_TYPES.includes(type)) return;
        this._binaryType = type;
        if (this._receiver) this._receiver._binaryType = type;
      }
      /**
       * @type {Number}
       */
      get bufferedAmount() {
        if (!this._socket) return this._bufferedAmount;
        return this._socket._writableState.length + this._sender._bufferedBytes;
      }
      /**
       * @type {String}
       */
      get extensions() {
        return Object.keys(this._extensions).join();
      }
      /**
       * @type {Boolean}
       */
      get isPaused() {
        return this._paused;
      }
      /**
       * @type {Function}
       */
      /* istanbul ignore next */
      get onclose() {
        return null;
      }
      /**
       * @type {Function}
       */
      /* istanbul ignore next */
      get onerror() {
        return null;
      }
      /**
       * @type {Function}
       */
      /* istanbul ignore next */
      get onopen() {
        return null;
      }
      /**
       * @type {Function}
       */
      /* istanbul ignore next */
      get onmessage() {
        return null;
      }
      /**
       * @type {String}
       */
      get protocol() {
        return this._protocol;
      }
      /**
       * @type {Number}
       */
      get readyState() {
        return this._readyState;
      }
      /**
       * @type {String}
       */
      get url() {
        return this._url;
      }
      /**
       * Set up the socket and the internal resources.
       *
       * @param {Duplex} socket The network socket between the server and client
       * @param {Buffer} head The first packet of the upgraded stream
       * @param {Object} options Options object
       * @param {Boolean} [options.allowSynchronousEvents=false] Specifies whether
       *     any of the `'message'`, `'ping'`, and `'pong'` events can be emitted
       *     multiple times in the same tick
       * @param {Function} [options.generateMask] The function used to generate the
       *     masking key
       * @param {Number} [options.maxPayload=0] The maximum allowed message size
       * @param {Boolean} [options.skipUTF8Validation=false] Specifies whether or
       *     not to skip UTF-8 validation for text and close messages
       * @private
       */
      setSocket(socket, head, options) {
        const receiver = new Receiver2({
          allowSynchronousEvents: options.allowSynchronousEvents,
          binaryType: this.binaryType,
          extensions: this._extensions,
          isServer: this._isServer,
          maxPayload: options.maxPayload,
          skipUTF8Validation: options.skipUTF8Validation
        });
        const sender = new Sender2(socket, this._extensions, options.generateMask);
        this._receiver = receiver;
        this._sender = sender;
        this._socket = socket;
        receiver[kWebSocket] = this;
        sender[kWebSocket] = this;
        socket[kWebSocket] = this;
        receiver.on("conclude", receiverOnConclude);
        receiver.on("drain", receiverOnDrain);
        receiver.on("error", receiverOnError);
        receiver.on("message", receiverOnMessage);
        receiver.on("ping", receiverOnPing);
        receiver.on("pong", receiverOnPong);
        sender.onerror = senderOnError;
        if (socket.setTimeout) socket.setTimeout(0);
        if (socket.setNoDelay) socket.setNoDelay();
        if (head.length > 0) socket.unshift(head);
        socket.on("close", socketOnClose);
        socket.on("data", socketOnData);
        socket.on("end", socketOnEnd);
        socket.on("error", socketOnError);
        this._readyState = _WebSocket.OPEN;
        this.emit("open");
      }
      /**
       * Emit the `'close'` event.
       *
       * @private
       */
      emitClose() {
        if (!this._socket) {
          this._readyState = _WebSocket.CLOSED;
          this.emit("close", this._closeCode, this._closeMessage);
          return;
        }
        if (this._extensions[PerMessageDeflate.extensionName]) {
          this._extensions[PerMessageDeflate.extensionName].cleanup();
        }
        this._receiver.removeAllListeners();
        this._readyState = _WebSocket.CLOSED;
        this.emit("close", this._closeCode, this._closeMessage);
      }
      /**
       * Start a closing handshake.
       *
       *          +----------+   +-----------+   +----------+
       *     - - -|ws.close()|-->|close frame|-->|ws.close()|- - -
       *    |     +----------+   +-----------+   +----------+     |
       *          +----------+   +-----------+         |
       * CLOSING  |ws.close()|<--|close frame|<--+-----+       CLOSING
       *          +----------+   +-----------+   |
       *    |           |                        |   +---+        |
       *                +------------------------+-->|fin| - - - -
       *    |         +---+                      |   +---+
       *     - - - - -|fin|<---------------------+
       *              +---+
       *
       * @param {Number} [code] Status code explaining why the connection is closing
       * @param {(String|Buffer)} [data] The reason why the connection is
       *     closing
       * @public
       */
      close(code, data) {
        if (this.readyState === _WebSocket.CLOSED) return;
        if (this.readyState === _WebSocket.CONNECTING) {
          const msg = "WebSocket was closed before the connection was established";
          abortHandshake(this, this._req, msg);
          return;
        }
        if (this.readyState === _WebSocket.CLOSING) {
          if (this._closeFrameSent && (this._closeFrameReceived || this._receiver._writableState.errorEmitted)) {
            this._socket.end();
          }
          return;
        }
        this._readyState = _WebSocket.CLOSING;
        this._sender.close(code, data, !this._isServer, (err) => {
          if (err) return;
          this._closeFrameSent = true;
          if (this._closeFrameReceived || this._receiver._writableState.errorEmitted) {
            this._socket.end();
          }
        });
        setCloseTimer(this);
      }
      /**
       * Pause the socket.
       *
       * @public
       */
      pause() {
        if (this.readyState === _WebSocket.CONNECTING || this.readyState === _WebSocket.CLOSED) {
          return;
        }
        this._paused = true;
        this._socket.pause();
      }
      /**
       * Send a ping.
       *
       * @param {*} [data] The data to send
       * @param {Boolean} [mask] Indicates whether or not to mask `data`
       * @param {Function} [cb] Callback which is executed when the ping is sent
       * @public
       */
      ping(data, mask, cb) {
        if (this.readyState === _WebSocket.CONNECTING) {
          throw new Error("WebSocket is not open: readyState 0 (CONNECTING)");
        }
        if (typeof data === "function") {
          cb = data;
          data = mask = void 0;
        } else if (typeof mask === "function") {
          cb = mask;
          mask = void 0;
        }
        if (typeof data === "number") data = data.toString();
        if (this.readyState !== _WebSocket.OPEN) {
          sendAfterClose(this, data, cb);
          return;
        }
        if (mask === void 0) mask = !this._isServer;
        this._sender.ping(data || EMPTY_BUFFER, mask, cb);
      }
      /**
       * Send a pong.
       *
       * @param {*} [data] The data to send
       * @param {Boolean} [mask] Indicates whether or not to mask `data`
       * @param {Function} [cb] Callback which is executed when the pong is sent
       * @public
       */
      pong(data, mask, cb) {
        if (this.readyState === _WebSocket.CONNECTING) {
          throw new Error("WebSocket is not open: readyState 0 (CONNECTING)");
        }
        if (typeof data === "function") {
          cb = data;
          data = mask = void 0;
        } else if (typeof mask === "function") {
          cb = mask;
          mask = void 0;
        }
        if (typeof data === "number") data = data.toString();
        if (this.readyState !== _WebSocket.OPEN) {
          sendAfterClose(this, data, cb);
          return;
        }
        if (mask === void 0) mask = !this._isServer;
        this._sender.pong(data || EMPTY_BUFFER, mask, cb);
      }
      /**
       * Resume the socket.
       *
       * @public
       */
      resume() {
        if (this.readyState === _WebSocket.CONNECTING || this.readyState === _WebSocket.CLOSED) {
          return;
        }
        this._paused = false;
        if (!this._receiver._writableState.needDrain) this._socket.resume();
      }
      /**
       * Send a data message.
       *
       * @param {*} data The message to send
       * @param {Object} [options] Options object
       * @param {Boolean} [options.binary] Specifies whether `data` is binary or
       *     text
       * @param {Boolean} [options.compress] Specifies whether or not to compress
       *     `data`
       * @param {Boolean} [options.fin=true] Specifies whether the fragment is the
       *     last one
       * @param {Boolean} [options.mask] Specifies whether or not to mask `data`
       * @param {Function} [cb] Callback which is executed when data is written out
       * @public
       */
      send(data, options, cb) {
        if (this.readyState === _WebSocket.CONNECTING) {
          throw new Error("WebSocket is not open: readyState 0 (CONNECTING)");
        }
        if (typeof options === "function") {
          cb = options;
          options = {};
        }
        if (typeof data === "number") data = data.toString();
        if (this.readyState !== _WebSocket.OPEN) {
          sendAfterClose(this, data, cb);
          return;
        }
        const opts = {
          binary: typeof data !== "string",
          mask: !this._isServer,
          compress: true,
          fin: true,
          ...options
        };
        if (!this._extensions[PerMessageDeflate.extensionName]) {
          opts.compress = false;
        }
        this._sender.send(data || EMPTY_BUFFER, opts, cb);
      }
      /**
       * Forcibly close the connection.
       *
       * @public
       */
      terminate() {
        if (this.readyState === _WebSocket.CLOSED) return;
        if (this.readyState === _WebSocket.CONNECTING) {
          const msg = "WebSocket was closed before the connection was established";
          abortHandshake(this, this._req, msg);
          return;
        }
        if (this._socket) {
          this._readyState = _WebSocket.CLOSING;
          this._socket.destroy();
        }
      }
    };
    Object.defineProperty(WebSocket2, "CONNECTING", {
      enumerable: true,
      value: readyStates.indexOf("CONNECTING")
    });
    Object.defineProperty(WebSocket2.prototype, "CONNECTING", {
      enumerable: true,
      value: readyStates.indexOf("CONNECTING")
    });
    Object.defineProperty(WebSocket2, "OPEN", {
      enumerable: true,
      value: readyStates.indexOf("OPEN")
    });
    Object.defineProperty(WebSocket2.prototype, "OPEN", {
      enumerable: true,
      value: readyStates.indexOf("OPEN")
    });
    Object.defineProperty(WebSocket2, "CLOSING", {
      enumerable: true,
      value: readyStates.indexOf("CLOSING")
    });
    Object.defineProperty(WebSocket2.prototype, "CLOSING", {
      enumerable: true,
      value: readyStates.indexOf("CLOSING")
    });
    Object.defineProperty(WebSocket2, "CLOSED", {
      enumerable: true,
      value: readyStates.indexOf("CLOSED")
    });
    Object.defineProperty(WebSocket2.prototype, "CLOSED", {
      enumerable: true,
      value: readyStates.indexOf("CLOSED")
    });
    [
      "binaryType",
      "bufferedAmount",
      "extensions",
      "isPaused",
      "protocol",
      "readyState",
      "url"
    ].forEach((property) => {
      Object.defineProperty(WebSocket2.prototype, property, { enumerable: true });
    });
    ["open", "error", "close", "message"].forEach((method) => {
      Object.defineProperty(WebSocket2.prototype, `on${method}`, {
        enumerable: true,
        get() {
          for (const listener of this.listeners(method)) {
            if (listener[kForOnEventAttribute]) return listener[kListener];
          }
          return null;
        },
        set(handler) {
          for (const listener of this.listeners(method)) {
            if (listener[kForOnEventAttribute]) {
              this.removeListener(method, listener);
              break;
            }
          }
          if (typeof handler !== "function") return;
          this.addEventListener(method, handler, {
            [kForOnEventAttribute]: true
          });
        }
      });
    });
    WebSocket2.prototype.addEventListener = addEventListener;
    WebSocket2.prototype.removeEventListener = removeEventListener;
    module2.exports = WebSocket2;
    function initAsClient(websocket, address, protocols, options) {
      const opts = {
        allowSynchronousEvents: true,
        autoPong: true,
        protocolVersion: protocolVersions[1],
        maxPayload: 100 * 1024 * 1024,
        skipUTF8Validation: false,
        perMessageDeflate: true,
        followRedirects: false,
        maxRedirects: 10,
        ...options,
        socketPath: void 0,
        hostname: void 0,
        protocol: void 0,
        timeout: void 0,
        method: "GET",
        host: void 0,
        path: void 0,
        port: void 0
      };
      websocket._autoPong = opts.autoPong;
      if (!protocolVersions.includes(opts.protocolVersion)) {
        throw new RangeError(
          `Unsupported protocol version: ${opts.protocolVersion} (supported versions: ${protocolVersions.join(", ")})`
        );
      }
      let parsedUrl;
      if (address instanceof URL) {
        parsedUrl = address;
      } else {
        try {
          parsedUrl = new URL(address);
        } catch (e) {
          throw new SyntaxError(`Invalid URL: ${address}`);
        }
      }
      if (parsedUrl.protocol === "http:") {
        parsedUrl.protocol = "ws:";
      } else if (parsedUrl.protocol === "https:") {
        parsedUrl.protocol = "wss:";
      }
      websocket._url = parsedUrl.href;
      const isSecure = parsedUrl.protocol === "wss:";
      const isIpcUrl = parsedUrl.protocol === "ws+unix:";
      let invalidUrlMessage;
      if (parsedUrl.protocol !== "ws:" && !isSecure && !isIpcUrl) {
        invalidUrlMessage = `The URL's protocol must be one of "ws:", "wss:", "http:", "https:", or "ws+unix:"`;
      } else if (isIpcUrl && !parsedUrl.pathname) {
        invalidUrlMessage = "The URL's pathname is empty";
      } else if (parsedUrl.hash) {
        invalidUrlMessage = "The URL contains a fragment identifier";
      }
      if (invalidUrlMessage) {
        const err = new SyntaxError(invalidUrlMessage);
        if (websocket._redirects === 0) {
          throw err;
        } else {
          emitErrorAndClose(websocket, err);
          return;
        }
      }
      const defaultPort = isSecure ? 443 : 80;
      const key = randomBytes(16).toString("base64");
      const request = isSecure ? https.request : http.request;
      const protocolSet = /* @__PURE__ */ new Set();
      let perMessageDeflate;
      opts.createConnection = opts.createConnection || (isSecure ? tlsConnect : netConnect);
      opts.defaultPort = opts.defaultPort || defaultPort;
      opts.port = parsedUrl.port || defaultPort;
      opts.host = parsedUrl.hostname.startsWith("[") ? parsedUrl.hostname.slice(1, -1) : parsedUrl.hostname;
      opts.headers = {
        ...opts.headers,
        "Sec-WebSocket-Version": opts.protocolVersion,
        "Sec-WebSocket-Key": key,
        Connection: "Upgrade",
        Upgrade: "websocket"
      };
      opts.path = parsedUrl.pathname + parsedUrl.search;
      opts.timeout = opts.handshakeTimeout;
      if (opts.perMessageDeflate) {
        perMessageDeflate = new PerMessageDeflate(
          opts.perMessageDeflate !== true ? opts.perMessageDeflate : {},
          false,
          opts.maxPayload
        );
        opts.headers["Sec-WebSocket-Extensions"] = format({
          [PerMessageDeflate.extensionName]: perMessageDeflate.offer()
        });
      }
      if (protocols.length) {
        for (const protocol of protocols) {
          if (typeof protocol !== "string" || !subprotocolRegex.test(protocol) || protocolSet.has(protocol)) {
            throw new SyntaxError(
              "An invalid or duplicated subprotocol was specified"
            );
          }
          protocolSet.add(protocol);
        }
        opts.headers["Sec-WebSocket-Protocol"] = protocols.join(",");
      }
      if (opts.origin) {
        if (opts.protocolVersion < 13) {
          opts.headers["Sec-WebSocket-Origin"] = opts.origin;
        } else {
          opts.headers.Origin = opts.origin;
        }
      }
      if (parsedUrl.username || parsedUrl.password) {
        opts.auth = `${parsedUrl.username}:${parsedUrl.password}`;
      }
      if (isIpcUrl) {
        const parts = opts.path.split(":");
        opts.socketPath = parts[0];
        opts.path = parts[1];
      }
      let req;
      if (opts.followRedirects) {
        if (websocket._redirects === 0) {
          websocket._originalIpc = isIpcUrl;
          websocket._originalSecure = isSecure;
          websocket._originalHostOrSocketPath = isIpcUrl ? opts.socketPath : parsedUrl.host;
          const headers = options && options.headers;
          options = { ...options, headers: {} };
          if (headers) {
            for (const [key2, value] of Object.entries(headers)) {
              options.headers[key2.toLowerCase()] = value;
            }
          }
        } else if (websocket.listenerCount("redirect") === 0) {
          const isSameHost = isIpcUrl ? websocket._originalIpc ? opts.socketPath === websocket._originalHostOrSocketPath : false : websocket._originalIpc ? false : parsedUrl.host === websocket._originalHostOrSocketPath;
          if (!isSameHost || websocket._originalSecure && !isSecure) {
            delete opts.headers.authorization;
            delete opts.headers.cookie;
            if (!isSameHost) delete opts.headers.host;
            opts.auth = void 0;
          }
        }
        if (opts.auth && !options.headers.authorization) {
          options.headers.authorization = "Basic " + Buffer.from(opts.auth).toString("base64");
        }
        req = websocket._req = request(opts);
        if (websocket._redirects) {
          websocket.emit("redirect", websocket.url, req);
        }
      } else {
        req = websocket._req = request(opts);
      }
      if (opts.timeout) {
        req.on("timeout", () => {
          abortHandshake(websocket, req, "Opening handshake has timed out");
        });
      }
      req.on("error", (err) => {
        if (req === null || req[kAborted]) return;
        req = websocket._req = null;
        emitErrorAndClose(websocket, err);
      });
      req.on("response", (res) => {
        const location = res.headers.location;
        const statusCode = res.statusCode;
        if (location && opts.followRedirects && statusCode >= 300 && statusCode < 400) {
          if (++websocket._redirects > opts.maxRedirects) {
            abortHandshake(websocket, req, "Maximum redirects exceeded");
            return;
          }
          req.abort();
          let addr;
          try {
            addr = new URL(location, address);
          } catch (e) {
            const err = new SyntaxError(`Invalid URL: ${location}`);
            emitErrorAndClose(websocket, err);
            return;
          }
          initAsClient(websocket, addr, protocols, options);
        } else if (!websocket.emit("unexpected-response", req, res)) {
          abortHandshake(
            websocket,
            req,
            `Unexpected server response: ${res.statusCode}`
          );
        }
      });
      req.on("upgrade", (res, socket, head) => {
        websocket.emit("upgrade", res);
        if (websocket.readyState !== WebSocket2.CONNECTING) return;
        req = websocket._req = null;
        const upgrade = res.headers.upgrade;
        if (upgrade === void 0 || upgrade.toLowerCase() !== "websocket") {
          abortHandshake(websocket, socket, "Invalid Upgrade header");
          return;
        }
        const digest = createHash("sha1").update(key + GUID).digest("base64");
        if (res.headers["sec-websocket-accept"] !== digest) {
          abortHandshake(websocket, socket, "Invalid Sec-WebSocket-Accept header");
          return;
        }
        const serverProt = res.headers["sec-websocket-protocol"];
        let protError;
        if (serverProt !== void 0) {
          if (!protocolSet.size) {
            protError = "Server sent a subprotocol but none was requested";
          } else if (!protocolSet.has(serverProt)) {
            protError = "Server sent an invalid subprotocol";
          }
        } else if (protocolSet.size) {
          protError = "Server sent no subprotocol";
        }
        if (protError) {
          abortHandshake(websocket, socket, protError);
          return;
        }
        if (serverProt) websocket._protocol = serverProt;
        const secWebSocketExtensions = res.headers["sec-websocket-extensions"];
        if (secWebSocketExtensions !== void 0) {
          if (!perMessageDeflate) {
            const message = "Server sent a Sec-WebSocket-Extensions header but no extension was requested";
            abortHandshake(websocket, socket, message);
            return;
          }
          let extensions;
          try {
            extensions = parse(secWebSocketExtensions);
          } catch (err) {
            const message = "Invalid Sec-WebSocket-Extensions header";
            abortHandshake(websocket, socket, message);
            return;
          }
          const extensionNames = Object.keys(extensions);
          if (extensionNames.length !== 1 || extensionNames[0] !== PerMessageDeflate.extensionName) {
            const message = "Server indicated an extension that was not requested";
            abortHandshake(websocket, socket, message);
            return;
          }
          try {
            perMessageDeflate.accept(extensions[PerMessageDeflate.extensionName]);
          } catch (err) {
            const message = "Invalid Sec-WebSocket-Extensions header";
            abortHandshake(websocket, socket, message);
            return;
          }
          websocket._extensions[PerMessageDeflate.extensionName] = perMessageDeflate;
        }
        websocket.setSocket(socket, head, {
          allowSynchronousEvents: opts.allowSynchronousEvents,
          generateMask: opts.generateMask,
          maxPayload: opts.maxPayload,
          skipUTF8Validation: opts.skipUTF8Validation
        });
      });
      if (opts.finishRequest) {
        opts.finishRequest(req, websocket);
      } else {
        req.end();
      }
    }
    function emitErrorAndClose(websocket, err) {
      websocket._readyState = WebSocket2.CLOSING;
      websocket._errorEmitted = true;
      websocket.emit("error", err);
      websocket.emitClose();
    }
    function netConnect(options) {
      options.path = options.socketPath;
      return net.connect(options);
    }
    function tlsConnect(options) {
      options.path = void 0;
      if (!options.servername && options.servername !== "") {
        options.servername = net.isIP(options.host) ? "" : options.host;
      }
      return tls.connect(options);
    }
    function abortHandshake(websocket, stream, message) {
      websocket._readyState = WebSocket2.CLOSING;
      const err = new Error(message);
      Error.captureStackTrace(err, abortHandshake);
      if (stream.setHeader) {
        stream[kAborted] = true;
        stream.abort();
        if (stream.socket && !stream.socket.destroyed) {
          stream.socket.destroy();
        }
        process.nextTick(emitErrorAndClose, websocket, err);
      } else {
        stream.destroy(err);
        stream.once("error", websocket.emit.bind(websocket, "error"));
        stream.once("close", websocket.emitClose.bind(websocket));
      }
    }
    function sendAfterClose(websocket, data, cb) {
      if (data) {
        const length = isBlob(data) ? data.size : toBuffer(data).length;
        if (websocket._socket) websocket._sender._bufferedBytes += length;
        else websocket._bufferedAmount += length;
      }
      if (cb) {
        const err = new Error(
          `WebSocket is not open: readyState ${websocket.readyState} (${readyStates[websocket.readyState]})`
        );
        process.nextTick(cb, err);
      }
    }
    function receiverOnConclude(code, reason) {
      const websocket = this[kWebSocket];
      websocket._closeFrameReceived = true;
      websocket._closeMessage = reason;
      websocket._closeCode = code;
      if (websocket._socket[kWebSocket] === void 0) return;
      websocket._socket.removeListener("data", socketOnData);
      process.nextTick(resume, websocket._socket);
      if (code === 1005) websocket.close();
      else websocket.close(code, reason);
    }
    function receiverOnDrain() {
      const websocket = this[kWebSocket];
      if (!websocket.isPaused) websocket._socket.resume();
    }
    function receiverOnError(err) {
      const websocket = this[kWebSocket];
      if (websocket._socket[kWebSocket] !== void 0) {
        websocket._socket.removeListener("data", socketOnData);
        process.nextTick(resume, websocket._socket);
        websocket.close(err[kStatusCode]);
      }
      if (!websocket._errorEmitted) {
        websocket._errorEmitted = true;
        websocket.emit("error", err);
      }
    }
    function receiverOnFinish() {
      this[kWebSocket].emitClose();
    }
    function receiverOnMessage(data, isBinary) {
      this[kWebSocket].emit("message", data, isBinary);
    }
    function receiverOnPing(data) {
      const websocket = this[kWebSocket];
      if (websocket._autoPong) websocket.pong(data, !this._isServer, NOOP);
      websocket.emit("ping", data);
    }
    function receiverOnPong(data) {
      this[kWebSocket].emit("pong", data);
    }
    function resume(stream) {
      stream.resume();
    }
    function senderOnError(err) {
      const websocket = this[kWebSocket];
      if (websocket.readyState === WebSocket2.CLOSED) return;
      if (websocket.readyState === WebSocket2.OPEN) {
        websocket._readyState = WebSocket2.CLOSING;
        setCloseTimer(websocket);
      }
      this._socket.end();
      if (!websocket._errorEmitted) {
        websocket._errorEmitted = true;
        websocket.emit("error", err);
      }
    }
    function setCloseTimer(websocket) {
      websocket._closeTimer = setTimeout(
        websocket._socket.destroy.bind(websocket._socket),
        closeTimeout
      );
    }
    function socketOnClose() {
      const websocket = this[kWebSocket];
      this.removeListener("close", socketOnClose);
      this.removeListener("data", socketOnData);
      this.removeListener("end", socketOnEnd);
      websocket._readyState = WebSocket2.CLOSING;
      let chunk;
      if (!this._readableState.endEmitted && !websocket._closeFrameReceived && !websocket._receiver._writableState.errorEmitted && (chunk = websocket._socket.read()) !== null) {
        websocket._receiver.write(chunk);
      }
      websocket._receiver.end();
      this[kWebSocket] = void 0;
      clearTimeout(websocket._closeTimer);
      if (websocket._receiver._writableState.finished || websocket._receiver._writableState.errorEmitted) {
        websocket.emitClose();
      } else {
        websocket._receiver.on("error", receiverOnFinish);
        websocket._receiver.on("finish", receiverOnFinish);
      }
    }
    function socketOnData(chunk) {
      if (!this[kWebSocket]._receiver.write(chunk)) {
        this.pause();
      }
    }
    function socketOnEnd() {
      const websocket = this[kWebSocket];
      websocket._readyState = WebSocket2.CLOSING;
      websocket._receiver.end();
      this.end();
    }
    function socketOnError() {
      const websocket = this[kWebSocket];
      this.removeListener("error", socketOnError);
      this.on("error", NOOP);
      if (websocket) {
        websocket._readyState = WebSocket2.CLOSING;
        this.destroy();
      }
    }
  }
});

// node_modules/ws/lib/stream.js
var require_stream = __commonJS({
  "node_modules/ws/lib/stream.js"(exports2, module2) {
    "use strict";
    var WebSocket2 = require_websocket();
    var { Duplex } = require("stream");
    function emitClose(stream) {
      stream.emit("close");
    }
    function duplexOnEnd() {
      if (!this.destroyed && this._writableState.finished) {
        this.destroy();
      }
    }
    function duplexOnError(err) {
      this.removeListener("error", duplexOnError);
      this.destroy();
      if (this.listenerCount("error") === 0) {
        this.emit("error", err);
      }
    }
    function createWebSocketStream2(ws, options) {
      let terminateOnDestroy = true;
      const duplex = new Duplex({
        ...options,
        autoDestroy: false,
        emitClose: false,
        objectMode: false,
        writableObjectMode: false
      });
      ws.on("message", function message(msg, isBinary) {
        const data = !isBinary && duplex._readableState.objectMode ? msg.toString() : msg;
        if (!duplex.push(data)) ws.pause();
      });
      ws.once("error", function error(err) {
        if (duplex.destroyed) return;
        terminateOnDestroy = false;
        duplex.destroy(err);
      });
      ws.once("close", function close() {
        if (duplex.destroyed) return;
        duplex.push(null);
      });
      duplex._destroy = function(err, callback) {
        if (ws.readyState === ws.CLOSED) {
          callback(err);
          process.nextTick(emitClose, duplex);
          return;
        }
        let called = false;
        ws.once("error", function error(err2) {
          called = true;
          callback(err2);
        });
        ws.once("close", function close() {
          if (!called) callback(err);
          process.nextTick(emitClose, duplex);
        });
        if (terminateOnDestroy) ws.terminate();
      };
      duplex._final = function(callback) {
        if (ws.readyState === ws.CONNECTING) {
          ws.once("open", function open() {
            duplex._final(callback);
          });
          return;
        }
        if (ws._socket === null) return;
        if (ws._socket._writableState.finished) {
          callback();
          if (duplex._readableState.endEmitted) duplex.destroy();
        } else {
          ws._socket.once("finish", function finish() {
            callback();
          });
          ws.close();
        }
      };
      duplex._read = function() {
        if (ws.isPaused) ws.resume();
      };
      duplex._write = function(chunk, encoding, callback) {
        if (ws.readyState === ws.CONNECTING) {
          ws.once("open", function open() {
            duplex._write(chunk, encoding, callback);
          });
          return;
        }
        ws.send(chunk, callback);
      };
      duplex.on("end", duplexOnEnd);
      duplex.on("error", duplexOnError);
      return duplex;
    }
    module2.exports = createWebSocketStream2;
  }
});

// node_modules/ws/lib/subprotocol.js
var require_subprotocol = __commonJS({
  "node_modules/ws/lib/subprotocol.js"(exports2, module2) {
    "use strict";
    var { tokenChars } = require_validation();
    function parse(header) {
      const protocols = /* @__PURE__ */ new Set();
      let start = -1;
      let end = -1;
      let i = 0;
      for (i; i < header.length; i++) {
        const code = header.charCodeAt(i);
        if (end === -1 && tokenChars[code] === 1) {
          if (start === -1) start = i;
        } else if (i !== 0 && (code === 32 || code === 9)) {
          if (end === -1 && start !== -1) end = i;
        } else if (code === 44) {
          if (start === -1) {
            throw new SyntaxError(`Unexpected character at index ${i}`);
          }
          if (end === -1) end = i;
          const protocol2 = header.slice(start, end);
          if (protocols.has(protocol2)) {
            throw new SyntaxError(`The "${protocol2}" subprotocol is duplicated`);
          }
          protocols.add(protocol2);
          start = end = -1;
        } else {
          throw new SyntaxError(`Unexpected character at index ${i}`);
        }
      }
      if (start === -1 || end !== -1) {
        throw new SyntaxError("Unexpected end of input");
      }
      const protocol = header.slice(start, i);
      if (protocols.has(protocol)) {
        throw new SyntaxError(`The "${protocol}" subprotocol is duplicated`);
      }
      protocols.add(protocol);
      return protocols;
    }
    module2.exports = { parse };
  }
});

// node_modules/ws/lib/websocket-server.js
var require_websocket_server = __commonJS({
  "node_modules/ws/lib/websocket-server.js"(exports2, module2) {
    "use strict";
    var EventEmitter2 = require("events");
    var http = require("http");
    var { Duplex } = require("stream");
    var { createHash } = require("crypto");
    var extension = require_extension();
    var PerMessageDeflate = require_permessage_deflate();
    var subprotocol = require_subprotocol();
    var WebSocket2 = require_websocket();
    var { GUID, kWebSocket } = require_constants();
    var keyRegex = /^[+/0-9A-Za-z]{22}==$/;
    var RUNNING = 0;
    var CLOSING = 1;
    var CLOSED = 2;
    var WebSocketServer2 = class extends EventEmitter2 {
      /**
       * Create a `WebSocketServer` instance.
       *
       * @param {Object} options Configuration options
       * @param {Boolean} [options.allowSynchronousEvents=true] Specifies whether
       *     any of the `'message'`, `'ping'`, and `'pong'` events can be emitted
       *     multiple times in the same tick
       * @param {Boolean} [options.autoPong=true] Specifies whether or not to
       *     automatically send a pong in response to a ping
       * @param {Number} [options.backlog=511] The maximum length of the queue of
       *     pending connections
       * @param {Boolean} [options.clientTracking=true] Specifies whether or not to
       *     track clients
       * @param {Function} [options.handleProtocols] A hook to handle protocols
       * @param {String} [options.host] The hostname where to bind the server
       * @param {Number} [options.maxPayload=104857600] The maximum allowed message
       *     size
       * @param {Boolean} [options.noServer=false] Enable no server mode
       * @param {String} [options.path] Accept only connections matching this path
       * @param {(Boolean|Object)} [options.perMessageDeflate=false] Enable/disable
       *     permessage-deflate
       * @param {Number} [options.port] The port where to bind the server
       * @param {(http.Server|https.Server)} [options.server] A pre-created HTTP/S
       *     server to use
       * @param {Boolean} [options.skipUTF8Validation=false] Specifies whether or
       *     not to skip UTF-8 validation for text and close messages
       * @param {Function} [options.verifyClient] A hook to reject connections
       * @param {Function} [options.WebSocket=WebSocket] Specifies the `WebSocket`
       *     class to use. It must be the `WebSocket` class or class that extends it
       * @param {Function} [callback] A listener for the `listening` event
       */
      constructor(options, callback) {
        super();
        options = {
          allowSynchronousEvents: true,
          autoPong: true,
          maxPayload: 100 * 1024 * 1024,
          skipUTF8Validation: false,
          perMessageDeflate: false,
          handleProtocols: null,
          clientTracking: true,
          verifyClient: null,
          noServer: false,
          backlog: null,
          // use default (511 as implemented in net.js)
          server: null,
          host: null,
          path: null,
          port: null,
          WebSocket: WebSocket2,
          ...options
        };
        if (options.port == null && !options.server && !options.noServer || options.port != null && (options.server || options.noServer) || options.server && options.noServer) {
          throw new TypeError(
            'One and only one of the "port", "server", or "noServer" options must be specified'
          );
        }
        if (options.port != null) {
          this._server = http.createServer((req, res) => {
            const body = http.STATUS_CODES[426];
            res.writeHead(426, {
              "Content-Length": body.length,
              "Content-Type": "text/plain"
            });
            res.end(body);
          });
          this._server.listen(
            options.port,
            options.host,
            options.backlog,
            callback
          );
        } else if (options.server) {
          this._server = options.server;
        }
        if (this._server) {
          const emitConnection = this.emit.bind(this, "connection");
          this._removeListeners = addListeners(this._server, {
            listening: this.emit.bind(this, "listening"),
            error: this.emit.bind(this, "error"),
            upgrade: (req, socket, head) => {
              this.handleUpgrade(req, socket, head, emitConnection);
            }
          });
        }
        if (options.perMessageDeflate === true) options.perMessageDeflate = {};
        if (options.clientTracking) {
          this.clients = /* @__PURE__ */ new Set();
          this._shouldEmitClose = false;
        }
        this.options = options;
        this._state = RUNNING;
      }
      /**
       * Returns the bound address, the address family name, and port of the server
       * as reported by the operating system if listening on an IP socket.
       * If the server is listening on a pipe or UNIX domain socket, the name is
       * returned as a string.
       *
       * @return {(Object|String|null)} The address of the server
       * @public
       */
      address() {
        if (this.options.noServer) {
          throw new Error('The server is operating in "noServer" mode');
        }
        if (!this._server) return null;
        return this._server.address();
      }
      /**
       * Stop the server from accepting new connections and emit the `'close'` event
       * when all existing connections are closed.
       *
       * @param {Function} [cb] A one-time listener for the `'close'` event
       * @public
       */
      close(cb) {
        if (this._state === CLOSED) {
          if (cb) {
            this.once("close", () => {
              cb(new Error("The server is not running"));
            });
          }
          process.nextTick(emitClose, this);
          return;
        }
        if (cb) this.once("close", cb);
        if (this._state === CLOSING) return;
        this._state = CLOSING;
        if (this.options.noServer || this.options.server) {
          if (this._server) {
            this._removeListeners();
            this._removeListeners = this._server = null;
          }
          if (this.clients) {
            if (!this.clients.size) {
              process.nextTick(emitClose, this);
            } else {
              this._shouldEmitClose = true;
            }
          } else {
            process.nextTick(emitClose, this);
          }
        } else {
          const server = this._server;
          this._removeListeners();
          this._removeListeners = this._server = null;
          server.close(() => {
            emitClose(this);
          });
        }
      }
      /**
       * See if a given request should be handled by this server instance.
       *
       * @param {http.IncomingMessage} req Request object to inspect
       * @return {Boolean} `true` if the request is valid, else `false`
       * @public
       */
      shouldHandle(req) {
        if (this.options.path) {
          const index = req.url.indexOf("?");
          const pathname = index !== -1 ? req.url.slice(0, index) : req.url;
          if (pathname !== this.options.path) return false;
        }
        return true;
      }
      /**
       * Handle a HTTP Upgrade request.
       *
       * @param {http.IncomingMessage} req The request object
       * @param {Duplex} socket The network socket between the server and client
       * @param {Buffer} head The first packet of the upgraded stream
       * @param {Function} cb Callback
       * @public
       */
      handleUpgrade(req, socket, head, cb) {
        socket.on("error", socketOnError);
        const key = req.headers["sec-websocket-key"];
        const upgrade = req.headers.upgrade;
        const version = +req.headers["sec-websocket-version"];
        if (req.method !== "GET") {
          const message = "Invalid HTTP method";
          abortHandshakeOrEmitwsClientError(this, req, socket, 405, message);
          return;
        }
        if (upgrade === void 0 || upgrade.toLowerCase() !== "websocket") {
          const message = "Invalid Upgrade header";
          abortHandshakeOrEmitwsClientError(this, req, socket, 400, message);
          return;
        }
        if (key === void 0 || !keyRegex.test(key)) {
          const message = "Missing or invalid Sec-WebSocket-Key header";
          abortHandshakeOrEmitwsClientError(this, req, socket, 400, message);
          return;
        }
        if (version !== 13 && version !== 8) {
          const message = "Missing or invalid Sec-WebSocket-Version header";
          abortHandshakeOrEmitwsClientError(this, req, socket, 400, message, {
            "Sec-WebSocket-Version": "13, 8"
          });
          return;
        }
        if (!this.shouldHandle(req)) {
          abortHandshake(socket, 400);
          return;
        }
        const secWebSocketProtocol = req.headers["sec-websocket-protocol"];
        let protocols = /* @__PURE__ */ new Set();
        if (secWebSocketProtocol !== void 0) {
          try {
            protocols = subprotocol.parse(secWebSocketProtocol);
          } catch (err) {
            const message = "Invalid Sec-WebSocket-Protocol header";
            abortHandshakeOrEmitwsClientError(this, req, socket, 400, message);
            return;
          }
        }
        const secWebSocketExtensions = req.headers["sec-websocket-extensions"];
        const extensions = {};
        if (this.options.perMessageDeflate && secWebSocketExtensions !== void 0) {
          const perMessageDeflate = new PerMessageDeflate(
            this.options.perMessageDeflate,
            true,
            this.options.maxPayload
          );
          try {
            const offers = extension.parse(secWebSocketExtensions);
            if (offers[PerMessageDeflate.extensionName]) {
              perMessageDeflate.accept(offers[PerMessageDeflate.extensionName]);
              extensions[PerMessageDeflate.extensionName] = perMessageDeflate;
            }
          } catch (err) {
            const message = "Invalid or unacceptable Sec-WebSocket-Extensions header";
            abortHandshakeOrEmitwsClientError(this, req, socket, 400, message);
            return;
          }
        }
        if (this.options.verifyClient) {
          const info = {
            origin: req.headers[`${version === 8 ? "sec-websocket-origin" : "origin"}`],
            secure: !!(req.socket.authorized || req.socket.encrypted),
            req
          };
          if (this.options.verifyClient.length === 2) {
            this.options.verifyClient(info, (verified, code, message, headers) => {
              if (!verified) {
                return abortHandshake(socket, code || 401, message, headers);
              }
              this.completeUpgrade(
                extensions,
                key,
                protocols,
                req,
                socket,
                head,
                cb
              );
            });
            return;
          }
          if (!this.options.verifyClient(info)) return abortHandshake(socket, 401);
        }
        this.completeUpgrade(extensions, key, protocols, req, socket, head, cb);
      }
      /**
       * Upgrade the connection to WebSocket.
       *
       * @param {Object} extensions The accepted extensions
       * @param {String} key The value of the `Sec-WebSocket-Key` header
       * @param {Set} protocols The subprotocols
       * @param {http.IncomingMessage} req The request object
       * @param {Duplex} socket The network socket between the server and client
       * @param {Buffer} head The first packet of the upgraded stream
       * @param {Function} cb Callback
       * @throws {Error} If called more than once with the same socket
       * @private
       */
      completeUpgrade(extensions, key, protocols, req, socket, head, cb) {
        if (!socket.readable || !socket.writable) return socket.destroy();
        if (socket[kWebSocket]) {
          throw new Error(
            "server.handleUpgrade() was called more than once with the same socket, possibly due to a misconfiguration"
          );
        }
        if (this._state > RUNNING) return abortHandshake(socket, 503);
        const digest = createHash("sha1").update(key + GUID).digest("base64");
        const headers = [
          "HTTP/1.1 101 Switching Protocols",
          "Upgrade: websocket",
          "Connection: Upgrade",
          `Sec-WebSocket-Accept: ${digest}`
        ];
        const ws = new this.options.WebSocket(null, void 0, this.options);
        if (protocols.size) {
          const protocol = this.options.handleProtocols ? this.options.handleProtocols(protocols, req) : protocols.values().next().value;
          if (protocol) {
            headers.push(`Sec-WebSocket-Protocol: ${protocol}`);
            ws._protocol = protocol;
          }
        }
        if (extensions[PerMessageDeflate.extensionName]) {
          const params = extensions[PerMessageDeflate.extensionName].params;
          const value = extension.format({
            [PerMessageDeflate.extensionName]: [params]
          });
          headers.push(`Sec-WebSocket-Extensions: ${value}`);
          ws._extensions = extensions;
        }
        this.emit("headers", headers, req);
        socket.write(headers.concat("\r\n").join("\r\n"));
        socket.removeListener("error", socketOnError);
        ws.setSocket(socket, head, {
          allowSynchronousEvents: this.options.allowSynchronousEvents,
          maxPayload: this.options.maxPayload,
          skipUTF8Validation: this.options.skipUTF8Validation
        });
        if (this.clients) {
          this.clients.add(ws);
          ws.on("close", () => {
            this.clients.delete(ws);
            if (this._shouldEmitClose && !this.clients.size) {
              process.nextTick(emitClose, this);
            }
          });
        }
        cb(ws, req);
      }
    };
    module2.exports = WebSocketServer2;
    function addListeners(server, map) {
      for (const event of Object.keys(map)) server.on(event, map[event]);
      return function removeListeners() {
        for (const event of Object.keys(map)) {
          server.removeListener(event, map[event]);
        }
      };
    }
    function emitClose(server) {
      server._state = CLOSED;
      server.emit("close");
    }
    function socketOnError() {
      this.destroy();
    }
    function abortHandshake(socket, code, message, headers) {
      message = message || http.STATUS_CODES[code];
      headers = {
        Connection: "close",
        "Content-Type": "text/html",
        "Content-Length": Buffer.byteLength(message),
        ...headers
      };
      socket.once("finish", socket.destroy);
      socket.end(
        `HTTP/1.1 ${code} ${http.STATUS_CODES[code]}\r
` + Object.keys(headers).map((h) => `${h}: ${headers[h]}`).join("\r\n") + "\r\n\r\n" + message
      );
    }
    function abortHandshakeOrEmitwsClientError(server, req, socket, code, message, headers) {
      if (server.listenerCount("wsClientError")) {
        const err = new Error(message);
        Error.captureStackTrace(err, abortHandshakeOrEmitwsClientError);
        server.emit("wsClientError", err, socket, req);
      } else {
        abortHandshake(socket, code, message, headers);
      }
    }
  }
});

// src/third-party/RemoteDebugCodex.js
var require_RemoteDebugCodex = __commonJS({
  "src/third-party/RemoteDebugCodex.js"(exports2) {
    "use strict";
    !(function(require2, directRequire) {
      "use strict";
      Object.defineProperty(exports2, "__esModule", {
        value: true
      }), exports2.model = exports2.wrapClientResponseDataFormatToProto = exports2.unwrapClientProtoToDataFormat = exports2.bufferToUint8Array = exports2.uint8ArrayToBuffer = exports2.unwrapProtoToDataFormat = exports2.unwrapDebugMessageData = exports2.wrapOutgoingToProto = exports2.wrapDebugMessageData = exports2.clientRequestCmdForType = exports2.requestCmdForType = void 0;
      const e = require2("zlib"), o = require2("./WARemoteDebugProtobuf.js"), t = require2("./RemoteDebugConstants.js"), s = require2("./RemoteDebugUtils.js"), a = { e: (msg) => {
        console.error(msg);
      } };
      let n;
      function r(e2) {
        return t.ResponseType[e2] || t.ClientRequestType[e2] || "<unknown>";
      }
      function i(e2) {
        switch (e2) {
          case t.RequestType.Login:
            return t.RequestCmd.Login;
          case t.RequestType.EventNotifyBegin:
            return t.RequestCmd.EventNotifyBegin;
          case t.RequestType.EventNotifyBlock:
            return t.RequestCmd.EventNotifyBlock;
          case t.RequestType.EventNotifyEnd:
            return t.RequestCmd.EventNotifyEnd;
          case t.RequestType.Heartbeat:
            return t.RequestCmd.Heartbeat;
          case t.RequestType.JoinRoom:
            return t.RequestCmd.JoinRoom;
          case t.RequestType.MessageNotifyParallelly:
            return t.RequestCmd.MessageNotifyParallelly;
          case t.RequestType.MessageNotify:
            return t.RequestCmd.MessageNotify;
          case t.RequestType.QuitRoom:
            return t.RequestCmd.QuitRoom;
          case t.RequestType.SendDebugMessage:
            return t.RequestCmd.SendDebugMessage;
          case t.RequestType.SyncMessage:
            return t.RequestCmd.SyncMessage;
          case t.RequestType.SendDebugMessageParallelly:
            return t.RequestCmd.SendDebugMessageParallelly;
          case t.ResponseType.MessageNotifyParallelly:
            return t.RequestCmd.MessageNotifyParallelly;
          default:
            return t.RequestCmd.Unknown;
        }
      }
      function m(e2) {
        switch (e2) {
          case t.ClientResponseType.Login:
            return t.ClientRequestCmd.Login;
          case t.ClientResponseType.EventNotifyBegin:
            return t.ClientRequestCmd.EventNotifyBegin;
          case t.ClientResponseType.EventNotifyBlock:
            return t.ClientRequestCmd.EventNotifyBlock;
          case t.ClientResponseType.EventNotifyEnd:
            return t.ClientRequestCmd.EventNotifyEnd;
          case t.ClientResponseType.Heartbeat:
            return t.ClientRequestCmd.Heartbeat;
          case t.ClientResponseType.JoinRoom:
            return t.ClientRequestCmd.JoinRoom;
          case t.ClientResponseType.MessageNotifyParallelly:
            return t.ClientRequestCmd.MessageNotifyParallelly;
          case t.ClientResponseType.MessageNotify:
            return t.ClientRequestCmd.MessageNotify;
          case t.ClientResponseType.QuitRoom:
            return t.ClientRequestCmd.QuitRoom;
          case t.ClientResponseType.SendDebugMessage:
            return t.ClientRequestCmd.SendDebugMessage;
          case t.ClientResponseType.SyncMessage:
            return t.ClientRequestCmd.SyncMessage;
          case t.ClientResponseType.SendDebugMessageParallelly:
            return t.ClientRequestCmd.SendDebugMessageParallelly;
          default:
            return t.ClientRequestCmd.Unknown;
        }
      }
      function b(r2, i2, m2 = 0) {
        let b2 = null;
        switch (i2) {
          case t.DebugMessageCategory.CallInterface: {
            const e2 = r2, t2 = {
              objName: e2.name,
              methodName: e2.method,
              methodArgList: e2.args.map((e3) => String(e3)),
              callId: e2.call_id
            }, n2 = o.mmbizwxadevremote.WARemoteDebug_CallInterface.verify(t2);
            (0, s.expect)(Boolean(n2), a).toBe(false).fail(() => {
              throw a.e("invalid callInterfaceObject obj", n2), n2;
            }), b2 = o.mmbizwxadevremote.WARemoteDebug_CallInterface.encode(t2).finish();
            break;
          }
          case t.DebugMessageCategory.EvaluateJavascriptResult: {
            const e2 = r2, t2 = {
              ret: e2.ret,
              evaluateId: e2.evaluate_id
            }, n2 = o.mmbizwxadevremote.WARemoteDebug_EvaluateJavascriptResult.verify(t2);
            (0, s.expect)(Boolean(n2), a).toBe(false).fail(() => {
              throw a.e("invalid EvaluateJavascriptResult obj", n2), n2;
            }), b2 = o.mmbizwxadevremote.WARemoteDebug_EvaluateJavascriptResult.encode(t2).finish();
            break;
          }
          case t.DebugMessageCategory.Ping: {
            const e2 = r2, t2 = {
              pingId: e2.ping_id,
              payload: e2.payload
            }, n2 = o.mmbizwxadevremote.WARemoteDebug_Ping.verify(t2);
            (0, s.expect)(Boolean(n2), a).toBe(false).fail(() => {
              throw a.e("invalid Ping obj", n2), n2;
            }), b2 = o.mmbizwxadevremote.WARemoteDebug_Ping.encode(t2).finish();
            break;
          }
          case t.DebugMessageCategory.Breakpoint: {
            const e2 = {
              isHit: Boolean(r2.is_hit)
            }, t2 = o.mmbizwxadevremote.WARemoteDebug_Breakpoint.verify(e2);
            (0, s.expect)(Boolean(t2), a).toBe(false).fail(() => {
              throw a.e("invalid Breakpoint obj", t2), t2;
            }), b2 = o.mmbizwxadevremote.WARemoteDebug_Breakpoint.encode(e2).finish();
            break;
          }
          case t.DebugMessageCategory.DomOp: {
            const e2 = r2, t2 = {
              params: e2.params,
              webviewId: e2.webview_id
            }, n2 = o.mmbizwxadevremote.WARemoteDebug_DomOp.verify(t2);
            (0, s.expect)(Boolean(n2), a).toBe(false).fail(() => {
              throw a.e("invalid DomOp obj", n2), n2;
            }), b2 = o.mmbizwxadevremote.WARemoteDebug_DomOp.encode(t2).finish();
            break;
          }
          case t.DebugMessageCategory.DomEvent: {
            const e2 = r2, t2 = {
              params: e2.params,
              webviewId: e2.webview_id
            }, n2 = o.mmbizwxadevremote.WARemoteDebug_DomEvent.verify(t2);
            (0, s.expect)(Boolean(n2), a).toBe(false).fail(() => {
              throw a.e("invalid DomOp obj", n2), n2;
            }), b2 = o.mmbizwxadevremote.WARemoteDebug_DomEvent.encode(t2).finish();
            break;
          }
          case t.DebugMessageCategory.ChromeDevtools: {
            const e2 = r2, t2 = {
              opId: e2.op_id,
              payload: e2.payload,
              jscontextId: e2.jscontext_id
            }, n2 = o.mmbizwxadevremote.WARemoteDebug_ChromeDevtools.verify(t2);
            (0, s.expect)(Boolean(n2), a).toBe(false).fail(() => {
              throw a.e("invalid chrome devtools object", n2), n2;
            }), b2 = o.mmbizwxadevremote.WARemoteDebug_ChromeDevtools.encode(t2).finish();
            break;
          }
          case t.DebugMessageCategory.ConnectJsContext: {
            const e2 = {
              jscontextId: r2.jscontext_id
            }, t2 = o.mmbizwxadevremote.WARemoteDebug_ConnectJsContext.verify(e2);
            (0, s.expect)(Boolean(t2), a).toBe(false).fail(() => {
              throw a.e("invalid connect js context object", t2), t2;
            }), b2 = o.mmbizwxadevremote.WARemoteDebug_ConnectJsContext.encode(e2).finish();
            break;
          }
          case t.DebugMessageCategory.CustomMessage: {
            const e2 = r2, t2 = {
              method: e2.method,
              payload: e2.payload,
              raw: e2.raw
            }, n2 = o.mmbizwxadevremote.WARemoteDebug_CustomMessage.verify(t2);
            (0, s.expect)(Boolean(n2), a).toBe(false).fail(() => {
              throw a.e("invalid custom message object", n2), n2;
            }), b2 = o.mmbizwxadevremote.WARemoteDebug_CustomMessage.encode(t2).finish();
            break;
          }
          default:
            throw a.e("invalid debug message category", i2), new Error("invalid debug message category " + i2);
        }
        let d2 = 0;
        if (b2 && m2 && 0 != (m2 & t.CompressAlgo.Zlib)) {
          Date.now();
          d2 = b2.byteLength, b2 = e.deflateSync(u(b2)), b2 = g(b2), n.compressionSavedBytes += d2 - b2.byteLength;
        }
        return {
          buffer: b2,
          originalSize: d2
        };
      }
      function d(e2) {
        return e2.map((e3) => {
          const o2 = b(e3.data, e3.category, e3.compress_algo);
          return {
            seq: e3.seq,
            delay: e3.delay,
            category: e3.category,
            data: o2.buffer,
            compressAlgo: e3.compress_algo,
            originalSize: o2.originalSize
          };
        });
      }
      function c(s2) {
        const r2 = "string" == typeof s2.data ? Buffer.from(s2.data) : s2.data;
        let i2 = r2, m2 = 0;
        if (r2 && s2.compressAlgo && 0 != (s2.compressAlgo & t.CompressAlgo.Zlib)) {
          Date.now();
          m2 = i2.byteLength, i2 = e.inflateSync(r2), n.compressionSavedBytes += i2.byteLength - m2;
        }
        let b2 = null;
        const d2 = s2.category;
        if (i2) switch (s2.category) {
          case t.DebugMessageCategory.Breakpoint: {
            const e2 = o.mmbizwxadevremote.WARemoteDebug_Breakpoint.decode(i2);
            b2 = {
              is_hit: o.mmbizwxadevremote.WARemoteDebug_Breakpoint.toObject(e2).isHit ? 1 : 0
            };
            break;
          }
          case t.DebugMessageCategory.CallInterface: {
            const e2 = o.mmbizwxadevremote.WARemoteDebug_CallInterface.decode(i2), t2 = o.mmbizwxadevremote.WARemoteDebug_CallInterface.toObject(e2);
            b2 = {
              name: t2.objName,
              method: t2.methodName,
              args: t2.methodArgList,
              call_id: t2.callId
            };
            break;
          }
          case t.DebugMessageCategory.CallInterfaceResult: {
            const e2 = o.mmbizwxadevremote.WARemoteDebug_CallInterfaceResult.decode(i2), t2 = o.mmbizwxadevremote.WARemoteDebug_CallInterfaceResult.toObject(e2);
            b2 = {
              ret: t2.ret,
              call_id: t2.callId,
              debug_info: t2.debugInfo
            };
            break;
          }
          case t.DebugMessageCategory.EvaluateJavascript: {
            const e2 = o.mmbizwxadevremote.WARemoteDebug_EvaluateJavascript.decode(i2), t2 = o.mmbizwxadevremote.WARemoteDebug_EvaluateJavascript.toObject(e2);
            b2 = {
              script: t2.script,
              evaluate_id: t2.evaluateId,
              debug_info: t2.debugInfo
            };
            break;
          }
          case t.DebugMessageCategory.EvaluateJavascriptResult: {
            const e2 = o.mmbizwxadevremote.WARemoteDebug_EvaluateJavascriptResult.decode(i2), t2 = o.mmbizwxadevremote.WARemoteDebug_EvaluateJavascriptResult.toObject(e2);
            b2 = {
              ret: t2.ret,
              evaluate_id: t2.evaluateId
            };
            break;
          }
          case t.DebugMessageCategory.Ping: {
            const e2 = o.mmbizwxadevremote.WARemoteDebug_Ping.decode(i2), t2 = o.mmbizwxadevremote.WARemoteDebug_Ping.toObject(e2);
            b2 = {
              ping_id: t2.pingId,
              payload: t2.payload
            };
            break;
          }
          case t.DebugMessageCategory.Pong: {
            const e2 = o.mmbizwxadevremote.WARemoteDebug_Pong.decode(i2), t2 = o.mmbizwxadevremote.WARemoteDebug_Pong.toObject(e2, {
              longs: Number
            });
            b2 = {
              ping_id: t2.pingId,
              network_type: t2.networkType,
              payload: t2.payload
            };
            break;
          }
          case t.DebugMessageCategory.SetupContext: {
            const e2 = o.mmbizwxadevremote.WARemoteDebug_SetupContext.decode(i2), t2 = o.mmbizwxadevremote.WARemoteDebug_SetupContext.toObject(e2);
            b2 = {
              register_interface: {
                obj_name: (t2.registerInterface || {}).objName,
                obj_methods: ((t2.registerInterface || {}).objMethodList || []).map((e3) => ({
                  method_name: e3.methodName,
                  method_args: e3.methodArgList
                }))
              },
              configure_js: t2.configureJs,
              public_js_md5: t2.publicJsMd5,
              three_js_md5: t2.threeJsMd5,
              device_info: {
                device_name: (t2.deviceInfo || {}).deviceName,
                device_model: (t2.deviceInfo || {}).deviceModel,
                os: (t2.deviceInfo || {}).systemVersion,
                wechat_version: (t2.deviceInfo || {}).wechatVersion,
                pixel_ratio: (t2.deviceInfo || {}).pixelRatio,
                screen_width: (t2.deviceInfo || {}).screenWidth,
                publib: (t2.deviceInfo || {}).publibVersion,
                user_agent: (t2.deviceInfo || {}).userAgent
              },
              support_compress_algo: t2.supportCompressAlgo
            };
            break;
          }
          case t.DebugMessageCategory.DomOp: {
            const e2 = o.mmbizwxadevremote.WARemoteDebug_DomOp.decode(i2), t2 = o.mmbizwxadevremote.WARemoteDebug_DomOp.toObject(e2);
            b2 = {
              params: t2.params,
              webview_id: t2.webviewId
            };
            break;
          }
          case t.DebugMessageCategory.DomEvent: {
            const e2 = o.mmbizwxadevremote.WARemoteDebug_DomEvent.decode(i2), t2 = o.mmbizwxadevremote.WARemoteDebug_DomEvent.toObject(e2);
            b2 = {
              params: t2.params,
              webview_id: t2.webviewId
            };
            break;
          }
          case t.DebugMessageCategory.NetworkDebugAPI: {
            const e2 = o.mmbizwxadevremote.WARemoteDebug_NetworkDebugAPI.decode(i2), t2 = o.mmbizwxadevremote.WARemoteDebug_NetworkDebugAPI.toObject(e2);
            b2 = {
              api_name: t2.apiName,
              task_id: t2.taskId,
              request_headers: t2.requestHeaders,
              timestamp: t2.timestamp
            };
            break;
          }
          case t.DebugMessageCategory.ChromeDevtools: {
            const e2 = o.mmbizwxadevremote.WARemoteDebug_ChromeDevtools.decode(i2), t2 = o.mmbizwxadevremote.WARemoteDebug_ChromeDevtools.toObject(e2);
            b2 = {
              op_id: t2.opId,
              payload: t2.payload,
              jscontext_id: t2.jscontextId
            };
            break;
          }
          case t.DebugMessageCategory.ChromeDevtoolsResult: {
            const e2 = o.mmbizwxadevremote.WARemoteDebug_ChromeDevtoolsResult.decode(i2), t2 = o.mmbizwxadevremote.WARemoteDebug_ChromeDevtoolsResult.toObject(e2);
            b2 = {
              op_id: t2.opId,
              payload: t2.payload,
              jscontext_id: t2.jscontextId
            };
            break;
          }
          case t.DebugMessageCategory.AddJsContext: {
            const e2 = o.mmbizwxadevremote.WARemoteDebug_AddJsContext.decode(i2), t2 = o.mmbizwxadevremote.WARemoteDebug_AddJsContext.toObject(e2);
            b2 = {
              jscontext_id: t2.jscontextId,
              jscontext_name: t2.jscontextName
            };
            break;
          }
          case t.DebugMessageCategory.RemoveJsContext: {
            const e2 = o.mmbizwxadevremote.WARemoteDebug_RemoveJsContext.decode(i2);
            b2 = {
              jscontext_id: o.mmbizwxadevremote.WARemoteDebug_RemoveJsContext.toObject(e2).jscontextId
            };
            break;
          }
          case t.DebugMessageCategory.ConnectJsContext: {
            const e2 = o.mmbizwxadevremote.WARemoteDebug_ConnectJsContext.decode(i2);
            b2 = {
              jscontext_id: o.mmbizwxadevremote.WARemoteDebug_ConnectJsContext.toObject(e2).jscontextId
            };
            break;
          }
          case t.DebugMessageCategory.CustomMessage: {
            const e2 = o.mmbizwxadevremote.WARemoteDebug_CustomMessage.decode(i2), t2 = o.mmbizwxadevremote.WARemoteDebug_CustomMessage.toObject(e2);
            b2 = {
              method: t2.method,
              payload: t2.payload,
              raw: t2.raw
            };
            break;
          }
          default:
            a.e("invalid debug object category"), b2 = null;
        }
        else b2 = null;
        return {
          seq: s2.seq || 0,
          delay: s2.after || 0,
          category: d2 || t.DebugMessageCategory.Ping,
          data: b2 || {},
          compress_algo: s2.compressAlgo || 0,
          original_size: s2.originalSize || m2
        };
      }
      function u(e2) {
        let o2 = Buffer.from(e2.buffer);
        return e2.byteLength !== e2.buffer.byteLength && (o2 = o2.slice(e2.byteOffset, e2.byteOffset + e2.byteLength)), o2;
      }
      function g(e2) {
        if (!e2) throw new Error("invalid buffer " + e2);
        if ("Uint8Array" === e2.constructor.name || e2.constructor === Uint8Array) return e2;
        "string" == typeof e2 && (e2 = Buffer.from(e2));
        const o2 = new Uint8Array(e2.length);
        for (let t2 = 0; t2 < e2.length; t2++) o2[t2] = e2[t2];
        return o2;
      }
      exports2.requestCmdForType = i, exports2.clientRequestCmdForType = m, exports2.wrapDebugMessageData = b, exports2.wrapOutgoingToProto = function(e2, n2, r2, m2 = false) {
        let b2 = null;
        switch (n2) {
          case t.RequestType.Login: {
            const t2 = e2, n3 = {
              baseRequest: {
                clientVersion: t2.base_request.clientversion
              },
              newticket: t2.newticket
            };
            t2.autodev && (n3.autodev = t2.autodev);
            const r3 = o.mmbizwxadevremote.WARemoteDebug_DevLoginReq.verify(n3);
            (0, s.expect)(Boolean(r3), a).toBe(false).fail(() => {
              throw a.e("invalid login request obj", r3), r3;
            }), b2 = o.mmbizwxadevremote.WARemoteDebug_DevLoginReq.encode(n3).finish();
            break;
          }
          case t.RequestType.JoinRoom: {
            const t2 = e2, n3 = {
              baseRequest: {
                clientVersion: t2.base_request.clientversion
              },
              appid: t2.appid,
              roomId: t2.room_id,
              wxpkgInfo: t2.wxpkg_info
            }, r3 = o.mmbizwxadevremote.WARemoteDebug_DevJoinRoomReq.verify(n3);
            (0, s.expect)(Boolean(r3), a).toBe(false).fail(() => {
              throw a.e("invalid join room request obj", r3), r3;
            }), b2 = o.mmbizwxadevremote.WARemoteDebug_DevJoinRoomReq.encode(n3).finish();
            break;
          }
          case t.RequestType.Heartbeat: {
            const t2 = e2, n3 = {
              baseRequest: {
                clientVersion: t2.base_request.clientversion
              },
              recvAck: t2.recv_ack
            }, r3 = o.mmbizwxadevremote.WARemoteDebug_DevHeartBeatReq.verify(n3);
            (0, s.expect)(Boolean(r3), a).toBe(false).fail(() => {
              throw a.e("invalid heartbeat request obj", r3), r3;
            }), b2 = o.mmbizwxadevremote.WARemoteDebug_DevHeartBeatReq.encode(n3).finish();
            break;
          }
          case t.RequestType.SendDebugMessageParallelly:
            if (m2) {
              const t2 = {
                debugMessageList: d(e2.debug_message)
              }, n3 = o.mmbizwxadevremote.WARemoteDebug_MessageNotify.verify(t2);
              (0, s.expect)(Boolean(n3), a).toBe(false).fail(() => {
                throw a.e("invalid SendDebugMessageParallelly request obj", n3), n3;
              }), b2 = o.mmbizwxadevremote.WARemoteDebug_MessageNotify.encode(t2).finish();
              break;
            }
            {
              const t2 = e2, n3 = {
                baseRequest: {
                  clientVersion: t2.base_request.clientversion
                },
                recvAck: t2.recv_ack,
                debugMessageList: d(t2.debug_message)
              }, r3 = o.mmbizwxadevremote.WARemoteDebug_NewSendDebugMessageReq.verify(n3);
              (0, s.expect)(Boolean(r3), a).toBe(false).fail(() => {
                throw a.e("invalid SendDebugMessageParallelly request obj", r3), r3;
              }), b2 = o.mmbizwxadevremote.WARemoteDebug_NewSendDebugMessageReq.encode(n3).finish();
              break;
            }
          case t.RequestType.SendDebugMessage: {
            const t2 = e2, n3 = {
              baseRequest: {
                clientVersion: t2.base_request.clientversion
              },
              recvAck: t2.recv_ack,
              debugMessageList: d(t2.debug_message)
            }, r3 = o.mmbizwxadevremote.WARemoteDebug_SendDebugMessageReq.verify(n3);
            (0, s.expect)(Boolean(r3), a).toBe(false).fail(() => {
              throw a.e("invalid SendDebugMessage request obj", r3), r3;
            }), b2 = o.mmbizwxadevremote.WARemoteDebug_SendDebugMessageReq.encode(n3).finish();
            break;
          }
          case t.RequestType.QuitRoom: {
            const t2 = {
              baseRequest: {
                clientVersion: e2.base_request.clientversion
              }
            }, n3 = o.mmbizwxadevremote.WARemoteDebug_DevQuitRoomReq.verify(t2);
            (0, s.expect)(Boolean(n3), a).toBe(false).fail(() => {
              throw a.e("invalid QuitRoom request obj", n3), n3;
            }), b2 = o.mmbizwxadevremote.WARemoteDebug_DevQuitRoomReq.encode(t2).finish();
            break;
          }
          case t.RequestType.SyncMessage: {
            const t2 = e2, n3 = {
              baseRequest: {
                clientVersion: t2.base_request.clientversion
              },
              minSeq: t2.min_seq
            };
            "number" == typeof t2.max_seq && (n3.maxSeq = t2.max_seq);
            const r3 = o.mmbizwxadevremote.WARemoteDebug_DevSyncMessageReq.verify(n3);
            (0, s.expect)(Boolean(r3), a).toBe(false).fail(() => {
              throw a.e("invalid SyncMessage request obj", r3), r3;
            }), b2 = o.mmbizwxadevremote.WARemoteDebug_DevSyncMessageReq.encode(n3).finish();
            break;
          }
          case t.ResponseType.MessageNotifyParallelly: {
            const e3 = {
              errcode: 0,
              errmsg: ""
            };
            b2 = o.mmbizwxadevremote.WARemoteDebug_SendDebugMessageResp.encode({
              baseResponse: e3
            }).finish();
            break;
          }
          default:
            throw a.e("error wrapping outgoing object, invalid type", n2), new Error("error wrapping outgoing object, invalid type " + n2);
        }
        const c2 = o.mmbizwxadevremote.WARemoteDebug_DataFormat.create({
          cmd: i(n2),
          uuid: r2,
          data: b2
        });
        return o.mmbizwxadevremote.WARemoteDebug_DataFormat.encode(c2).finish();
      }, exports2.unwrapDebugMessageData = c, exports2.unwrapProtoToDataFormat = function(e2) {
        const s2 = o.mmbizwxadevremote.WARemoteDebug_DataFormat.decode(e2), n2 = "string" == typeof s2.data ? Buffer.from(s2.data) : s2.data;
        let i2 = null;
        switch (s2.cmd) {
          case t.ResponseType.Heartbeat: {
            const e3 = o.mmbizwxadevremote.WARemoteDebug_DevHeartBeatResp.decode(n2);
            i2 = {
              base_response: o.mmbizwxadevremote.WARemoteDebug_DevHeartBeatResp.toObject(e3).baseResponse
            };
            break;
          }
          case t.ResponseType.Login: {
            const e3 = o.mmbizwxadevremote.WARemoteDebug_DevLoginResp.decode(n2), t2 = o.mmbizwxadevremote.WARemoteDebug_DevLoginResp.toObject(e3);
            i2 = {
              base_response: t2.baseResponse,
              room_info: {
                join_room: (t2.roomInfo || {}).joinRoom,
                original_md5: (t2.roomInfo || {}).originalMd5,
                room_status: (t2.roomInfo || {}).roomStatus,
                wx_conn_status: (t2.roomInfo || {}).wxConnStatus,
                dev_conn_status: (t2.roomInfo || {}).devConnStatus,
                room_id: (t2.roomInfo || {}).roomId
              }
            };
            break;
          }
          case t.ResponseType.EventNotifyEnd:
          case t.ResponseType.EventNotifyBlock:
          case t.ResponseType.EventNotifyBegin: {
            const e3 = o.mmbizwxadevremote.WARemoteDebug_EventNotify.decode(n2), t2 = o.mmbizwxadevremote.WARemoteDebug_EventNotify.toObject(e3);
            i2 = {
              base_response: Object.assign({}, t2.baseResponse || {})
            };
            break;
          }
          case t.ResponseType.JoinRoom: {
            const e3 = o.mmbizwxadevremote.WARemoteDebug_DevJoinRoomResp.decode(n2);
            i2 = {
              base_response: o.mmbizwxadevremote.WARemoteDebug_DevJoinRoomResp.toObject(e3).baseResponse
            };
            break;
          }
          case t.ResponseType.MessageNotifyParallelly:
          case t.ResponseType.MessageNotify: {
            const e3 = o.mmbizwxadevremote.WARemoteDebug_MessageNotify.decode(n2).debugMessageList, t2 = [];
            for (const o2 of e3) t2.push(c(o2));
            i2 = {
              debug_message: t2
            };
            break;
          }
          case t.ResponseType.QuitRoom: {
            const e3 = o.mmbizwxadevremote.WARemoteDebug_DevQuitRoomResp.decode(n2);
            i2 = {
              base_response: o.mmbizwxadevremote.WARemoteDebug_DevQuitRoomResp.toObject(e3).baseResponse
            };
            break;
          }
          case t.ResponseType.SendDebugMessageParallelly: {
            const e3 = o.mmbizwxadevremote.WARemoteDebug_NewSendDebugMessageResp.decode(n2), t2 = o.mmbizwxadevremote.WARemoteDebug_NewSendDebugMessageResp.toObject(e3);
            i2 = {
              base_response: t2.baseResponse,
              max_ack: t2.maxAck,
              min_ack: t2.minAck
            };
            break;
          }
          case t.ResponseType.SendDebugMessage: {
            const e3 = o.mmbizwxadevremote.WARemoteDebug_SendDebugMessageResp.decode(n2), t2 = o.mmbizwxadevremote.WARemoteDebug_SendDebugMessageResp.toObject(e3);
            i2 = {
              base_response: t2.baseResponse,
              send_ack: t2.sendAck
            };
            break;
          }
          case t.ResponseType.SyncMessage: {
            const e3 = o.mmbizwxadevremote.WARemoteDebug_DevSyncMessageResp.decode(n2), t2 = e3.debugMessageList, s3 = [];
            for (const e4 of t2) s3.push(c(e4));
            i2 = {
              debug_message: s3,
              send_ack: e3.sendAck,
              base_response: e3.baseResponse
            };
            break;
          }
          default:
            a.e("error receive invalid cmd", s2.cmd), i2 = {};
        }
        return {
          cmd: s2.cmd,
          uuid: s2.uuid,
          data: i2,
          _comment: r(s2.cmd)
        };
      }, exports2.uint8ArrayToBuffer = u, exports2.bufferToUint8Array = g, exports2.unwrapClientProtoToDataFormat = function(e2) {
        const s2 = o.mmbizwxadevremote.WARemoteDebug_DataFormat.decode(e2), n2 = "string" == typeof s2.data ? Buffer.from(s2.data) : s2.data;
        let i2 = null;
        switch (s2.cmd) {
          case t.ClientRequestCmd.Login: {
            const e3 = o.mmbizwxadevremote.WARemoteDebug_WxLoginReq.decode(n2), t2 = o.mmbizwxadevremote.WARemoteDebug_WxLoginReq.toObject(e3);
            i2 = {
              base_request: {
                clientversion: t2.baseRequest
              },
              loginticket: t2.loginTicket
            };
            break;
          }
          case t.ClientRequestCmd.Heartbeat: {
            const e3 = o.mmbizwxadevremote.WARemoteDebug_WxHeartBeatReq.decode(n2), t2 = o.mmbizwxadevremote.WARemoteDebug_WxHeartBeatReq.toObject(e3);
            i2 = {
              base_request: {
                clientversion: t2.baseRequest
              },
              recv_ack: t2.recvAck
            };
            break;
          }
          case t.ClientRequestCmd.JoinRoom: {
            const e3 = o.mmbizwxadevremote.WARemoteDebug_WxJoinRoomReq.decode(n2), t2 = o.mmbizwxadevremote.WARemoteDebug_WxJoinRoomReq.toObject(e3);
            i2 = {
              base_request: {
                clientversion: t2.baseRequest
              },
              wxpkg_info: t2.wxpkgInfo,
              username: t2.username,
              room_id: t2.roomId
            };
            break;
          }
          case t.ClientRequestCmd.QuitRoom: {
            const e3 = o.mmbizwxadevremote.WARemoteDebug_WxQuitRoomReq.decode(n2);
            i2 = {
              base_request: {
                clientversion: o.mmbizwxadevremote.WARemoteDebug_WxQuitRoomReq.toObject(e3).baseRequest
              }
            };
            break;
          }
          case t.ClientRequestCmd.SendDebugMessageParallelly: {
            const e3 = o.mmbizwxadevremote.WARemoteDebug_NewSendDebugMessageReq.decode(n2), t2 = o.mmbizwxadevremote.WARemoteDebug_NewSendDebugMessageReq.toObject(e3);
            i2 = {
              base_request: {
                clientversion: t2.baseRequest
              },
              debug_message: (t2.debugMessageList || []).map((e4) => c(e4)),
              recv_ack: t2.recvAck
            };
            break;
          }
          case t.ClientRequestCmd.SyncMessage: {
            const e3 = o.mmbizwxadevremote.WARemoteDebug_WxSyncMessageReq.decode(n2), t2 = o.mmbizwxadevremote.WARemoteDebug_WxSyncMessageReq.toObject(e3);
            i2 = {
              base_request: {
                clientversion: t2.baseRequest
              },
              min_seq: t2.minSeq,
              max_seq: t2.maxSeq
            };
            break;
          }
          default:
            a.e("error receive invalid cmd", s2.cmd), i2 = {};
        }
        return {
          cmd: s2.cmd,
          uuid: s2.uuid,
          data: i2,
          _comment: r(s2.cmd)
        };
      }, exports2.wrapClientResponseDataFormatToProto = function(e2, n2, r2) {
        let i2 = null;
        switch (n2) {
          case t.ClientResponseType.Login: {
            const t2 = e2, n3 = {
              baseResponse: {
                errcode: (t2.base_response || {}).errcode,
                errmsg: (t2.base_response || {}).errmsg
              },
              roomInfo: {
                joinRoom: (t2.room_info || {}).join_room,
                originalMd5: (t2.room_info || {}).original_md5,
                roomStatus: (t2.room_info || {}).room_status,
                wxConnStatus: (t2.room_info || {}).wx_conn_status,
                devConnStatus: (t2.room_info || {}).dev_conn_status,
                roomId: (t2.room_info || {}).room_id
              }
            }, r3 = o.mmbizwxadevremote.WARemoteDebug_WxLoginResp.verify(n3);
            (0, s.expect)(Boolean(r3), a).toBe(false).fail(() => {
              throw a.e("invalid client login response obj", r3), r3;
            }), i2 = o.mmbizwxadevremote.WARemoteDebug_WxLoginResp.encode(n3).finish();
            break;
          }
          case t.ClientResponseType.JoinRoom: {
            const t2 = {
              baseResponse: e2.base_response
            }, n3 = o.mmbizwxadevremote.WARemoteDebug_WxJoinRoomResp.verify(t2);
            (0, s.expect)(Boolean(n3), a).toBe(false).fail(() => {
              throw a.e("invalid client join room response obj", n3), n3;
            }), i2 = o.mmbizwxadevremote.WARemoteDebug_WxJoinRoomResp.encode(t2).finish();
            break;
          }
          case t.ClientResponseType.Heartbeat: {
            const t2 = {
              baseResponse: e2.base_response
            }, n3 = o.mmbizwxadevremote.WARemoteDebug_WxHeartBeatResp.verify(t2);
            (0, s.expect)(Boolean(n3), a).toBe(false).fail(() => {
              throw a.e("invalid client heartbeat response obj", n3), n3;
            }), i2 = o.mmbizwxadevremote.WARemoteDebug_WxHeartBeatResp.encode(t2).finish();
            break;
          }
          case t.ClientResponseType.SendDebugMessageParallelly: {
            const t2 = e2, n3 = {
              baseResponse: t2.base_response,
              maxAck: t2.max_ack,
              minAck: t2.min_ack
            }, r3 = o.mmbizwxadevremote.WARemoteDebug_NewSendDebugMessageResp.verify(n3);
            (0, s.expect)(Boolean(r3), a).toBe(false).fail(() => {
              throw a.e("invalid client SendDebugMessageParallelly response obj", r3), r3;
            }), i2 = o.mmbizwxadevremote.WARemoteDebug_NewSendDebugMessageResp.encode(n3).finish();
            break;
          }
          case t.ClientResponseType.QuitRoom: {
            const t2 = {
              baseResponse: e2.base_response
            }, n3 = o.mmbizwxadevremote.WARemoteDebug_WxQuitRoomResp.verify(t2);
            (0, s.expect)(Boolean(n3), a).toBe(false).fail(() => {
              throw a.e("invalid client QuitRoom response obj", n3), n3;
            }), i2 = o.mmbizwxadevremote.WARemoteDebug_WxQuitRoomResp.encode(t2).finish();
            break;
          }
          case t.ClientResponseType.SyncMessage: {
            const t2 = e2, n3 = {
              baseResponse: t2.base_response,
              debugMessageList: d(t2.debug_message),
              sendAck: t2.send_ack
            }, r3 = o.mmbizwxadevremote.WARemoteDebug_WxSyncMessageResp.verify(n3);
            (0, s.expect)(Boolean(r3), a).toBe(false).fail(() => {
              throw a.e("invalid client sync message response obj", r3), r3;
            }), i2 = o.mmbizwxadevremote.WARemoteDebug_WxSyncMessageResp.encode(n3).finish();
            break;
          }
          case t.ClientResponseType.MessageNotifyParallelly: {
            const t2 = {
              debugMessageList: d(e2.debug_message)
            }, n3 = o.mmbizwxadevremote.WARemoteDebug_MessageNotify.verify(t2);
            (0, s.expect)(Boolean(n3), a).toBe(false).fail(() => {
              throw a.e("invalid client MessageNotifyParallelly response obj", n3), n3;
            }), i2 = o.mmbizwxadevremote.WARemoteDebug_MessageNotify.encode(t2).finish();
            break;
          }
          case t.ClientResponseType.EventNotifyEnd:
          case t.ClientResponseType.EventNotifyBlock:
          case t.ClientResponseType.EventNotifyBegin: {
            const e3 = {}, t2 = o.mmbizwxadevremote.WARemoteDebug_EventNotify.verify(e3);
            (0, s.expect)(Boolean(t2), a).toBe(false).fail(() => {
              throw a.e("invalid client ClientEventNotify response obj", t2), t2;
            }), i2 = o.mmbizwxadevremote.WARemoteDebug_EventNotify.encode(e3).finish();
            break;
          }
          default:
            throw a.e("error wrapping outgoing object, invalid type", n2), new Error("error wrapping outgoing object, invalid type " + n2);
        }
        const b2 = o.mmbizwxadevremote.WARemoteDebug_DataFormat.create({
          cmd: m(n2),
          uuid: r2,
          data: i2
        });
        return o.mmbizwxadevremote.WARemoteDebug_DataFormat.encode(b2).finish();
      }, exports2.model = {
        resetStatistics() {
          n = {
            compressionSavedBytes: 0
          };
        },
        getCompressionSavedBytes: () => n.compressionSavedBytes || 0
      }, exports2.model.resetStatistics();
    })(require, require);
  }
});

// node_modules/@protobufjs/aspromise/index.js
var require_aspromise = __commonJS({
  "node_modules/@protobufjs/aspromise/index.js"(exports2, module2) {
    "use strict";
    module2.exports = asPromise;
    function asPromise(fn, ctx) {
      var params = new Array(arguments.length - 1), offset = 0, index = 2, pending = true;
      while (index < arguments.length)
        params[offset++] = arguments[index++];
      return new Promise(function executor(resolve, reject) {
        params[offset] = function callback(err) {
          if (pending) {
            pending = false;
            if (err)
              reject(err);
            else {
              var params2 = new Array(arguments.length - 1), offset2 = 0;
              while (offset2 < params2.length)
                params2[offset2++] = arguments[offset2];
              resolve.apply(null, params2);
            }
          }
        };
        try {
          fn.apply(ctx || null, params);
        } catch (err) {
          if (pending) {
            pending = false;
            reject(err);
          }
        }
      });
    }
  }
});

// node_modules/@protobufjs/base64/index.js
var require_base64 = __commonJS({
  "node_modules/@protobufjs/base64/index.js"(exports2) {
    "use strict";
    var base64 = exports2;
    base64.length = function length(string) {
      var p = string.length;
      if (!p)
        return 0;
      var n = 0;
      while (--p % 4 > 1 && string.charAt(p) === "=")
        ++n;
      return Math.ceil(string.length * 3) / 4 - n;
    };
    var b64 = new Array(64);
    var s64 = new Array(123);
    for (i = 0; i < 64; )
      s64[b64[i] = i < 26 ? i + 65 : i < 52 ? i + 71 : i < 62 ? i - 4 : i - 59 | 43] = i++;
    var i;
    base64.encode = function encode(buffer, start, end) {
      var parts = null, chunk = [];
      var i2 = 0, j = 0, t;
      while (start < end) {
        var b = buffer[start++];
        switch (j) {
          case 0:
            chunk[i2++] = b64[b >> 2];
            t = (b & 3) << 4;
            j = 1;
            break;
          case 1:
            chunk[i2++] = b64[t | b >> 4];
            t = (b & 15) << 2;
            j = 2;
            break;
          case 2:
            chunk[i2++] = b64[t | b >> 6];
            chunk[i2++] = b64[b & 63];
            j = 0;
            break;
        }
        if (i2 > 8191) {
          (parts || (parts = [])).push(String.fromCharCode.apply(String, chunk));
          i2 = 0;
        }
      }
      if (j) {
        chunk[i2++] = b64[t];
        chunk[i2++] = 61;
        if (j === 1)
          chunk[i2++] = 61;
      }
      if (parts) {
        if (i2)
          parts.push(String.fromCharCode.apply(String, chunk.slice(0, i2)));
        return parts.join("");
      }
      return String.fromCharCode.apply(String, chunk.slice(0, i2));
    };
    var invalidEncoding = "invalid encoding";
    base64.decode = function decode(string, buffer, offset) {
      var start = offset;
      var j = 0, t;
      for (var i2 = 0; i2 < string.length; ) {
        var c = string.charCodeAt(i2++);
        if (c === 61 && j > 1)
          break;
        if ((c = s64[c]) === void 0)
          throw Error(invalidEncoding);
        switch (j) {
          case 0:
            t = c;
            j = 1;
            break;
          case 1:
            buffer[offset++] = t << 2 | (c & 48) >> 4;
            t = c;
            j = 2;
            break;
          case 2:
            buffer[offset++] = (t & 15) << 4 | (c & 60) >> 2;
            t = c;
            j = 3;
            break;
          case 3:
            buffer[offset++] = (t & 3) << 6 | c;
            j = 0;
            break;
        }
      }
      if (j === 1)
        throw Error(invalidEncoding);
      return offset - start;
    };
    base64.test = function test(string) {
      return /^(?:[A-Za-z0-9+/]{4})*(?:[A-Za-z0-9+/]{2}==|[A-Za-z0-9+/]{3}=)?$/.test(string);
    };
  }
});

// node_modules/@protobufjs/eventemitter/index.js
var require_eventemitter = __commonJS({
  "node_modules/@protobufjs/eventemitter/index.js"(exports2, module2) {
    "use strict";
    module2.exports = EventEmitter2;
    function EventEmitter2() {
      this._listeners = {};
    }
    EventEmitter2.prototype.on = function on(evt, fn, ctx) {
      (this._listeners[evt] || (this._listeners[evt] = [])).push({
        fn,
        ctx: ctx || this
      });
      return this;
    };
    EventEmitter2.prototype.off = function off(evt, fn) {
      if (evt === void 0)
        this._listeners = {};
      else {
        if (fn === void 0)
          this._listeners[evt] = [];
        else {
          var listeners = this._listeners[evt];
          for (var i = 0; i < listeners.length; )
            if (listeners[i].fn === fn)
              listeners.splice(i, 1);
            else
              ++i;
        }
      }
      return this;
    };
    EventEmitter2.prototype.emit = function emit(evt) {
      var listeners = this._listeners[evt];
      if (listeners) {
        var args = [], i = 1;
        for (; i < arguments.length; )
          args.push(arguments[i++]);
        for (i = 0; i < listeners.length; )
          listeners[i].fn.apply(listeners[i++].ctx, args);
      }
      return this;
    };
  }
});

// node_modules/@protobufjs/float/index.js
var require_float = __commonJS({
  "node_modules/@protobufjs/float/index.js"(exports2, module2) {
    "use strict";
    module2.exports = factory(factory);
    function factory(exports3) {
      if (typeof Float32Array !== "undefined") (function() {
        var f32 = new Float32Array([-0]), f8b = new Uint8Array(f32.buffer), le = f8b[3] === 128;
        function writeFloat_f32_cpy(val, buf, pos) {
          f32[0] = val;
          buf[pos] = f8b[0];
          buf[pos + 1] = f8b[1];
          buf[pos + 2] = f8b[2];
          buf[pos + 3] = f8b[3];
        }
        function writeFloat_f32_rev(val, buf, pos) {
          f32[0] = val;
          buf[pos] = f8b[3];
          buf[pos + 1] = f8b[2];
          buf[pos + 2] = f8b[1];
          buf[pos + 3] = f8b[0];
        }
        exports3.writeFloatLE = le ? writeFloat_f32_cpy : writeFloat_f32_rev;
        exports3.writeFloatBE = le ? writeFloat_f32_rev : writeFloat_f32_cpy;
        function readFloat_f32_cpy(buf, pos) {
          f8b[0] = buf[pos];
          f8b[1] = buf[pos + 1];
          f8b[2] = buf[pos + 2];
          f8b[3] = buf[pos + 3];
          return f32[0];
        }
        function readFloat_f32_rev(buf, pos) {
          f8b[3] = buf[pos];
          f8b[2] = buf[pos + 1];
          f8b[1] = buf[pos + 2];
          f8b[0] = buf[pos + 3];
          return f32[0];
        }
        exports3.readFloatLE = le ? readFloat_f32_cpy : readFloat_f32_rev;
        exports3.readFloatBE = le ? readFloat_f32_rev : readFloat_f32_cpy;
      })();
      else (function() {
        function writeFloat_ieee754(writeUint, val, buf, pos) {
          var sign = val < 0 ? 1 : 0;
          if (sign)
            val = -val;
          if (val === 0)
            writeUint(1 / val > 0 ? (
              /* positive */
              0
            ) : (
              /* negative 0 */
              2147483648
            ), buf, pos);
          else if (isNaN(val))
            writeUint(2143289344, buf, pos);
          else if (val > 34028234663852886e22)
            writeUint((sign << 31 | 2139095040) >>> 0, buf, pos);
          else if (val < 11754943508222875e-54)
            writeUint((sign << 31 | Math.round(val / 1401298464324817e-60)) >>> 0, buf, pos);
          else {
            var exponent = Math.floor(Math.log(val) / Math.LN2), mantissa = Math.round(val * Math.pow(2, -exponent) * 8388608) & 8388607;
            writeUint((sign << 31 | exponent + 127 << 23 | mantissa) >>> 0, buf, pos);
          }
        }
        exports3.writeFloatLE = writeFloat_ieee754.bind(null, writeUintLE);
        exports3.writeFloatBE = writeFloat_ieee754.bind(null, writeUintBE);
        function readFloat_ieee754(readUint, buf, pos) {
          var uint = readUint(buf, pos), sign = (uint >> 31) * 2 + 1, exponent = uint >>> 23 & 255, mantissa = uint & 8388607;
          return exponent === 255 ? mantissa ? NaN : sign * Infinity : exponent === 0 ? sign * 1401298464324817e-60 * mantissa : sign * Math.pow(2, exponent - 150) * (mantissa + 8388608);
        }
        exports3.readFloatLE = readFloat_ieee754.bind(null, readUintLE);
        exports3.readFloatBE = readFloat_ieee754.bind(null, readUintBE);
      })();
      if (typeof Float64Array !== "undefined") (function() {
        var f64 = new Float64Array([-0]), f8b = new Uint8Array(f64.buffer), le = f8b[7] === 128;
        function writeDouble_f64_cpy(val, buf, pos) {
          f64[0] = val;
          buf[pos] = f8b[0];
          buf[pos + 1] = f8b[1];
          buf[pos + 2] = f8b[2];
          buf[pos + 3] = f8b[3];
          buf[pos + 4] = f8b[4];
          buf[pos + 5] = f8b[5];
          buf[pos + 6] = f8b[6];
          buf[pos + 7] = f8b[7];
        }
        function writeDouble_f64_rev(val, buf, pos) {
          f64[0] = val;
          buf[pos] = f8b[7];
          buf[pos + 1] = f8b[6];
          buf[pos + 2] = f8b[5];
          buf[pos + 3] = f8b[4];
          buf[pos + 4] = f8b[3];
          buf[pos + 5] = f8b[2];
          buf[pos + 6] = f8b[1];
          buf[pos + 7] = f8b[0];
        }
        exports3.writeDoubleLE = le ? writeDouble_f64_cpy : writeDouble_f64_rev;
        exports3.writeDoubleBE = le ? writeDouble_f64_rev : writeDouble_f64_cpy;
        function readDouble_f64_cpy(buf, pos) {
          f8b[0] = buf[pos];
          f8b[1] = buf[pos + 1];
          f8b[2] = buf[pos + 2];
          f8b[3] = buf[pos + 3];
          f8b[4] = buf[pos + 4];
          f8b[5] = buf[pos + 5];
          f8b[6] = buf[pos + 6];
          f8b[7] = buf[pos + 7];
          return f64[0];
        }
        function readDouble_f64_rev(buf, pos) {
          f8b[7] = buf[pos];
          f8b[6] = buf[pos + 1];
          f8b[5] = buf[pos + 2];
          f8b[4] = buf[pos + 3];
          f8b[3] = buf[pos + 4];
          f8b[2] = buf[pos + 5];
          f8b[1] = buf[pos + 6];
          f8b[0] = buf[pos + 7];
          return f64[0];
        }
        exports3.readDoubleLE = le ? readDouble_f64_cpy : readDouble_f64_rev;
        exports3.readDoubleBE = le ? readDouble_f64_rev : readDouble_f64_cpy;
      })();
      else (function() {
        function writeDouble_ieee754(writeUint, off0, off1, val, buf, pos) {
          var sign = val < 0 ? 1 : 0;
          if (sign)
            val = -val;
          if (val === 0) {
            writeUint(0, buf, pos + off0);
            writeUint(1 / val > 0 ? (
              /* positive */
              0
            ) : (
              /* negative 0 */
              2147483648
            ), buf, pos + off1);
          } else if (isNaN(val)) {
            writeUint(0, buf, pos + off0);
            writeUint(2146959360, buf, pos + off1);
          } else if (val > 17976931348623157e292) {
            writeUint(0, buf, pos + off0);
            writeUint((sign << 31 | 2146435072) >>> 0, buf, pos + off1);
          } else {
            var mantissa;
            if (val < 22250738585072014e-324) {
              mantissa = val / 5e-324;
              writeUint(mantissa >>> 0, buf, pos + off0);
              writeUint((sign << 31 | mantissa / 4294967296) >>> 0, buf, pos + off1);
            } else {
              var exponent = Math.floor(Math.log(val) / Math.LN2);
              if (exponent === 1024)
                exponent = 1023;
              mantissa = val * Math.pow(2, -exponent);
              writeUint(mantissa * 4503599627370496 >>> 0, buf, pos + off0);
              writeUint((sign << 31 | exponent + 1023 << 20 | mantissa * 1048576 & 1048575) >>> 0, buf, pos + off1);
            }
          }
        }
        exports3.writeDoubleLE = writeDouble_ieee754.bind(null, writeUintLE, 0, 4);
        exports3.writeDoubleBE = writeDouble_ieee754.bind(null, writeUintBE, 4, 0);
        function readDouble_ieee754(readUint, off0, off1, buf, pos) {
          var lo = readUint(buf, pos + off0), hi = readUint(buf, pos + off1);
          var sign = (hi >> 31) * 2 + 1, exponent = hi >>> 20 & 2047, mantissa = 4294967296 * (hi & 1048575) + lo;
          return exponent === 2047 ? mantissa ? NaN : sign * Infinity : exponent === 0 ? sign * 5e-324 * mantissa : sign * Math.pow(2, exponent - 1075) * (mantissa + 4503599627370496);
        }
        exports3.readDoubleLE = readDouble_ieee754.bind(null, readUintLE, 0, 4);
        exports3.readDoubleBE = readDouble_ieee754.bind(null, readUintBE, 4, 0);
      })();
      return exports3;
    }
    function writeUintLE(val, buf, pos) {
      buf[pos] = val & 255;
      buf[pos + 1] = val >>> 8 & 255;
      buf[pos + 2] = val >>> 16 & 255;
      buf[pos + 3] = val >>> 24;
    }
    function writeUintBE(val, buf, pos) {
      buf[pos] = val >>> 24;
      buf[pos + 1] = val >>> 16 & 255;
      buf[pos + 2] = val >>> 8 & 255;
      buf[pos + 3] = val & 255;
    }
    function readUintLE(buf, pos) {
      return (buf[pos] | buf[pos + 1] << 8 | buf[pos + 2] << 16 | buf[pos + 3] << 24) >>> 0;
    }
    function readUintBE(buf, pos) {
      return (buf[pos] << 24 | buf[pos + 1] << 16 | buf[pos + 2] << 8 | buf[pos + 3]) >>> 0;
    }
  }
});

// node_modules/@protobufjs/inquire/index.js
var require_inquire = __commonJS({
  "node_modules/@protobufjs/inquire/index.js"(exports, module) {
    "use strict";
    module.exports = inquire;
    function inquire(moduleName) {
      try {
        var mod = eval("quire".replace(/^/, "re"))(moduleName);
        if (mod && (mod.length || Object.keys(mod).length))
          return mod;
      } catch (e) {
      }
      return null;
    }
  }
});

// node_modules/@protobufjs/utf8/index.js
var require_utf8 = __commonJS({
  "node_modules/@protobufjs/utf8/index.js"(exports2) {
    "use strict";
    var utf8 = exports2;
    utf8.length = function utf8_length(string) {
      var len = 0, c = 0;
      for (var i = 0; i < string.length; ++i) {
        c = string.charCodeAt(i);
        if (c < 128)
          len += 1;
        else if (c < 2048)
          len += 2;
        else if ((c & 64512) === 55296 && (string.charCodeAt(i + 1) & 64512) === 56320) {
          ++i;
          len += 4;
        } else
          len += 3;
      }
      return len;
    };
    utf8.read = function utf8_read(buffer, start, end) {
      var len = end - start;
      if (len < 1)
        return "";
      var parts = null, chunk = [], i = 0, t;
      while (start < end) {
        t = buffer[start++];
        if (t < 128)
          chunk[i++] = t;
        else if (t > 191 && t < 224)
          chunk[i++] = (t & 31) << 6 | buffer[start++] & 63;
        else if (t > 239 && t < 365) {
          t = ((t & 7) << 18 | (buffer[start++] & 63) << 12 | (buffer[start++] & 63) << 6 | buffer[start++] & 63) - 65536;
          chunk[i++] = 55296 + (t >> 10);
          chunk[i++] = 56320 + (t & 1023);
        } else
          chunk[i++] = (t & 15) << 12 | (buffer[start++] & 63) << 6 | buffer[start++] & 63;
        if (i > 8191) {
          (parts || (parts = [])).push(String.fromCharCode.apply(String, chunk));
          i = 0;
        }
      }
      if (parts) {
        if (i)
          parts.push(String.fromCharCode.apply(String, chunk.slice(0, i)));
        return parts.join("");
      }
      return String.fromCharCode.apply(String, chunk.slice(0, i));
    };
    utf8.write = function utf8_write(string, buffer, offset) {
      var start = offset, c1, c2;
      for (var i = 0; i < string.length; ++i) {
        c1 = string.charCodeAt(i);
        if (c1 < 128) {
          buffer[offset++] = c1;
        } else if (c1 < 2048) {
          buffer[offset++] = c1 >> 6 | 192;
          buffer[offset++] = c1 & 63 | 128;
        } else if ((c1 & 64512) === 55296 && ((c2 = string.charCodeAt(i + 1)) & 64512) === 56320) {
          c1 = 65536 + ((c1 & 1023) << 10) + (c2 & 1023);
          ++i;
          buffer[offset++] = c1 >> 18 | 240;
          buffer[offset++] = c1 >> 12 & 63 | 128;
          buffer[offset++] = c1 >> 6 & 63 | 128;
          buffer[offset++] = c1 & 63 | 128;
        } else {
          buffer[offset++] = c1 >> 12 | 224;
          buffer[offset++] = c1 >> 6 & 63 | 128;
          buffer[offset++] = c1 & 63 | 128;
        }
      }
      return offset - start;
    };
  }
});

// node_modules/@protobufjs/pool/index.js
var require_pool = __commonJS({
  "node_modules/@protobufjs/pool/index.js"(exports2, module2) {
    "use strict";
    module2.exports = pool;
    function pool(alloc, slice, size) {
      var SIZE = size || 8192;
      var MAX = SIZE >>> 1;
      var slab = null;
      var offset = SIZE;
      return function pool_alloc(size2) {
        if (size2 < 1 || size2 > MAX)
          return alloc(size2);
        if (offset + size2 > SIZE) {
          slab = alloc(SIZE);
          offset = 0;
        }
        var buf = slice.call(slab, offset, offset += size2);
        if (offset & 7)
          offset = (offset | 7) + 1;
        return buf;
      };
    }
  }
});

// node_modules/protobufjs/src/util/longbits.js
var require_longbits = __commonJS({
  "node_modules/protobufjs/src/util/longbits.js"(exports2, module2) {
    "use strict";
    module2.exports = LongBits;
    var util = require_minimal();
    function LongBits(lo, hi) {
      this.lo = lo >>> 0;
      this.hi = hi >>> 0;
    }
    var zero = LongBits.zero = new LongBits(0, 0);
    zero.toNumber = function() {
      return 0;
    };
    zero.zzEncode = zero.zzDecode = function() {
      return this;
    };
    zero.length = function() {
      return 1;
    };
    var zeroHash = LongBits.zeroHash = "\0\0\0\0\0\0\0\0";
    LongBits.fromNumber = function fromNumber(value) {
      if (value === 0)
        return zero;
      var sign = value < 0;
      if (sign)
        value = -value;
      var lo = value >>> 0, hi = (value - lo) / 4294967296 >>> 0;
      if (sign) {
        hi = ~hi >>> 0;
        lo = ~lo >>> 0;
        if (++lo > 4294967295) {
          lo = 0;
          if (++hi > 4294967295)
            hi = 0;
        }
      }
      return new LongBits(lo, hi);
    };
    LongBits.from = function from(value) {
      if (typeof value === "number")
        return LongBits.fromNumber(value);
      if (util.isString(value)) {
        if (util.Long)
          value = util.Long.fromString(value);
        else
          return LongBits.fromNumber(parseInt(value, 10));
      }
      return value.low || value.high ? new LongBits(value.low >>> 0, value.high >>> 0) : zero;
    };
    LongBits.prototype.toNumber = function toNumber(unsigned) {
      if (!unsigned && this.hi >>> 31) {
        var lo = ~this.lo + 1 >>> 0, hi = ~this.hi >>> 0;
        if (!lo)
          hi = hi + 1 >>> 0;
        return -(lo + hi * 4294967296);
      }
      return this.lo + this.hi * 4294967296;
    };
    LongBits.prototype.toLong = function toLong(unsigned) {
      return util.Long ? new util.Long(this.lo | 0, this.hi | 0, Boolean(unsigned)) : { low: this.lo | 0, high: this.hi | 0, unsigned: Boolean(unsigned) };
    };
    var charCodeAt = String.prototype.charCodeAt;
    LongBits.fromHash = function fromHash(hash) {
      if (hash === zeroHash)
        return zero;
      return new LongBits(
        (charCodeAt.call(hash, 0) | charCodeAt.call(hash, 1) << 8 | charCodeAt.call(hash, 2) << 16 | charCodeAt.call(hash, 3) << 24) >>> 0,
        (charCodeAt.call(hash, 4) | charCodeAt.call(hash, 5) << 8 | charCodeAt.call(hash, 6) << 16 | charCodeAt.call(hash, 7) << 24) >>> 0
      );
    };
    LongBits.prototype.toHash = function toHash() {
      return String.fromCharCode(
        this.lo & 255,
        this.lo >>> 8 & 255,
        this.lo >>> 16 & 255,
        this.lo >>> 24,
        this.hi & 255,
        this.hi >>> 8 & 255,
        this.hi >>> 16 & 255,
        this.hi >>> 24
      );
    };
    LongBits.prototype.zzEncode = function zzEncode() {
      var mask = this.hi >> 31;
      this.hi = ((this.hi << 1 | this.lo >>> 31) ^ mask) >>> 0;
      this.lo = (this.lo << 1 ^ mask) >>> 0;
      return this;
    };
    LongBits.prototype.zzDecode = function zzDecode() {
      var mask = -(this.lo & 1);
      this.lo = ((this.lo >>> 1 | this.hi << 31) ^ mask) >>> 0;
      this.hi = (this.hi >>> 1 ^ mask) >>> 0;
      return this;
    };
    LongBits.prototype.length = function length() {
      var part0 = this.lo, part1 = (this.lo >>> 28 | this.hi << 4) >>> 0, part2 = this.hi >>> 24;
      return part2 === 0 ? part1 === 0 ? part0 < 16384 ? part0 < 128 ? 1 : 2 : part0 < 2097152 ? 3 : 4 : part1 < 16384 ? part1 < 128 ? 5 : 6 : part1 < 2097152 ? 7 : 8 : part2 < 128 ? 9 : 10;
    };
  }
});

// node_modules/protobufjs/src/util/minimal.js
var require_minimal = __commonJS({
  "node_modules/protobufjs/src/util/minimal.js"(exports2) {
    "use strict";
    var util = exports2;
    util.asPromise = require_aspromise();
    util.base64 = require_base64();
    util.EventEmitter = require_eventemitter();
    util.float = require_float();
    util.inquire = require_inquire();
    util.utf8 = require_utf8();
    util.pool = require_pool();
    util.LongBits = require_longbits();
    util.isNode = Boolean(typeof global !== "undefined" && global && global.process && global.process.versions && global.process.versions.node);
    util.global = util.isNode && global || typeof window !== "undefined" && window || typeof self !== "undefined" && self || exports2;
    util.emptyArray = Object.freeze ? Object.freeze([]) : (
      /* istanbul ignore next */
      []
    );
    util.emptyObject = Object.freeze ? Object.freeze({}) : (
      /* istanbul ignore next */
      {}
    );
    util.isInteger = Number.isInteger || /* istanbul ignore next */
    function isInteger(value) {
      return typeof value === "number" && isFinite(value) && Math.floor(value) === value;
    };
    util.isString = function isString(value) {
      return typeof value === "string" || value instanceof String;
    };
    util.isObject = function isObject(value) {
      return value && typeof value === "object";
    };
    util.isset = /**
     * Checks if a property on a message is considered to be present.
     * @param {Object} obj Plain object or message instance
     * @param {string} prop Property name
     * @returns {boolean} `true` if considered to be present, otherwise `false`
     */
    util.isSet = function isSet(obj, prop) {
      var value = obj[prop];
      if (value != null && obj.hasOwnProperty(prop))
        return typeof value !== "object" || (Array.isArray(value) ? value.length : Object.keys(value).length) > 0;
      return false;
    };
    util.Buffer = (function() {
      try {
        var Buffer2 = util.inquire("buffer").Buffer;
        return Buffer2.prototype.utf8Write ? Buffer2 : (
          /* istanbul ignore next */
          null
        );
      } catch (e) {
        return null;
      }
    })();
    util._Buffer_from = null;
    util._Buffer_allocUnsafe = null;
    util.newBuffer = function newBuffer(sizeOrArray) {
      return typeof sizeOrArray === "number" ? util.Buffer ? util._Buffer_allocUnsafe(sizeOrArray) : new util.Array(sizeOrArray) : util.Buffer ? util._Buffer_from(sizeOrArray) : typeof Uint8Array === "undefined" ? sizeOrArray : new Uint8Array(sizeOrArray);
    };
    util.Array = typeof Uint8Array !== "undefined" ? Uint8Array : Array;
    util.Long = /* istanbul ignore next */
    util.global.dcodeIO && /* istanbul ignore next */
    util.global.dcodeIO.Long || /* istanbul ignore next */
    util.global.Long || util.inquire("long");
    util.key2Re = /^true|false|0|1$/;
    util.key32Re = /^-?(?:0|[1-9][0-9]*)$/;
    util.key64Re = /^(?:[\\x00-\\xff]{8}|-?(?:0|[1-9][0-9]*))$/;
    util.longToHash = function longToHash(value) {
      return value ? util.LongBits.from(value).toHash() : util.LongBits.zeroHash;
    };
    util.longFromHash = function longFromHash(hash, unsigned) {
      var bits = util.LongBits.fromHash(hash);
      if (util.Long)
        return util.Long.fromBits(bits.lo, bits.hi, unsigned);
      return bits.toNumber(Boolean(unsigned));
    };
    function merge(dst, src, ifNotSet) {
      for (var keys = Object.keys(src), i = 0; i < keys.length; ++i)
        if (dst[keys[i]] === void 0 || !ifNotSet)
          dst[keys[i]] = src[keys[i]];
      return dst;
    }
    util.merge = merge;
    util.lcFirst = function lcFirst(str) {
      return str.charAt(0).toLowerCase() + str.substring(1);
    };
    function newError(name) {
      function CustomError(message, properties) {
        if (!(this instanceof CustomError))
          return new CustomError(message, properties);
        Object.defineProperty(this, "message", { get: function() {
          return message;
        } });
        if (Error.captureStackTrace)
          Error.captureStackTrace(this, CustomError);
        else
          Object.defineProperty(this, "stack", { value: new Error().stack || "" });
        if (properties)
          merge(this, properties);
      }
      CustomError.prototype = Object.create(Error.prototype, {
        constructor: {
          value: CustomError,
          writable: true,
          enumerable: false,
          configurable: true
        },
        name: {
          get: function get() {
            return name;
          },
          set: void 0,
          enumerable: false,
          // configurable: false would accurately preserve the behavior of
          // the original, but I'm guessing that was not intentional.
          // For an actual error subclass, this property would
          // be configurable.
          configurable: true
        },
        toString: {
          value: function value() {
            return this.name + ": " + this.message;
          },
          writable: true,
          enumerable: false,
          configurable: true
        }
      });
      return CustomError;
    }
    util.newError = newError;
    util.ProtocolError = newError("ProtocolError");
    util.oneOfGetter = function getOneOf(fieldNames) {
      var fieldMap = {};
      for (var i = 0; i < fieldNames.length; ++i)
        fieldMap[fieldNames[i]] = 1;
      return function() {
        for (var keys = Object.keys(this), i2 = keys.length - 1; i2 > -1; --i2)
          if (fieldMap[keys[i2]] === 1 && this[keys[i2]] !== void 0 && this[keys[i2]] !== null)
            return keys[i2];
      };
    };
    util.oneOfSetter = function setOneOf(fieldNames) {
      return function(name) {
        for (var i = 0; i < fieldNames.length; ++i)
          if (fieldNames[i] !== name)
            delete this[fieldNames[i]];
      };
    };
    util.toJSONOptions = {
      longs: String,
      enums: String,
      bytes: String,
      json: true
    };
    util._configure = function() {
      var Buffer2 = util.Buffer;
      if (!Buffer2) {
        util._Buffer_from = util._Buffer_allocUnsafe = null;
        return;
      }
      util._Buffer_from = Buffer2.from !== Uint8Array.from && Buffer2.from || /* istanbul ignore next */
      function Buffer_from(value, encoding) {
        return new Buffer2(value, encoding);
      };
      util._Buffer_allocUnsafe = Buffer2.allocUnsafe || /* istanbul ignore next */
      function Buffer_allocUnsafe(size) {
        return new Buffer2(size);
      };
    };
  }
});

// node_modules/protobufjs/src/writer.js
var require_writer = __commonJS({
  "node_modules/protobufjs/src/writer.js"(exports2, module2) {
    "use strict";
    module2.exports = Writer;
    var util = require_minimal();
    var BufferWriter;
    var LongBits = util.LongBits;
    var base64 = util.base64;
    var utf8 = util.utf8;
    function Op(fn, len, val) {
      this.fn = fn;
      this.len = len;
      this.next = void 0;
      this.val = val;
    }
    function noop() {
    }
    function State(writer) {
      this.head = writer.head;
      this.tail = writer.tail;
      this.len = writer.len;
      this.next = writer.states;
    }
    function Writer() {
      this.len = 0;
      this.head = new Op(noop, 0, 0);
      this.tail = this.head;
      this.states = null;
    }
    var create = function create2() {
      return util.Buffer ? function create_buffer_setup() {
        return (Writer.create = function create_buffer() {
          return new BufferWriter();
        })();
      } : function create_array() {
        return new Writer();
      };
    };
    Writer.create = create();
    Writer.alloc = function alloc(size) {
      return new util.Array(size);
    };
    if (util.Array !== Array)
      Writer.alloc = util.pool(Writer.alloc, util.Array.prototype.subarray);
    Writer.prototype._push = function push(fn, len, val) {
      this.tail = this.tail.next = new Op(fn, len, val);
      this.len += len;
      return this;
    };
    function writeByte(val, buf, pos) {
      buf[pos] = val & 255;
    }
    function writeVarint32(val, buf, pos) {
      while (val > 127) {
        buf[pos++] = val & 127 | 128;
        val >>>= 7;
      }
      buf[pos] = val;
    }
    function VarintOp(len, val) {
      this.len = len;
      this.next = void 0;
      this.val = val;
    }
    VarintOp.prototype = Object.create(Op.prototype);
    VarintOp.prototype.fn = writeVarint32;
    Writer.prototype.uint32 = function write_uint32(value) {
      this.len += (this.tail = this.tail.next = new VarintOp(
        (value = value >>> 0) < 128 ? 1 : value < 16384 ? 2 : value < 2097152 ? 3 : value < 268435456 ? 4 : 5,
        value
      )).len;
      return this;
    };
    Writer.prototype.int32 = function write_int32(value) {
      return value < 0 ? this._push(writeVarint64, 10, LongBits.fromNumber(value)) : this.uint32(value);
    };
    Writer.prototype.sint32 = function write_sint32(value) {
      return this.uint32((value << 1 ^ value >> 31) >>> 0);
    };
    function writeVarint64(val, buf, pos) {
      while (val.hi) {
        buf[pos++] = val.lo & 127 | 128;
        val.lo = (val.lo >>> 7 | val.hi << 25) >>> 0;
        val.hi >>>= 7;
      }
      while (val.lo > 127) {
        buf[pos++] = val.lo & 127 | 128;
        val.lo = val.lo >>> 7;
      }
      buf[pos++] = val.lo;
    }
    Writer.prototype.uint64 = function write_uint64(value) {
      var bits = LongBits.from(value);
      return this._push(writeVarint64, bits.length(), bits);
    };
    Writer.prototype.int64 = Writer.prototype.uint64;
    Writer.prototype.sint64 = function write_sint64(value) {
      var bits = LongBits.from(value).zzEncode();
      return this._push(writeVarint64, bits.length(), bits);
    };
    Writer.prototype.bool = function write_bool(value) {
      return this._push(writeByte, 1, value ? 1 : 0);
    };
    function writeFixed32(val, buf, pos) {
      buf[pos] = val & 255;
      buf[pos + 1] = val >>> 8 & 255;
      buf[pos + 2] = val >>> 16 & 255;
      buf[pos + 3] = val >>> 24;
    }
    Writer.prototype.fixed32 = function write_fixed32(value) {
      return this._push(writeFixed32, 4, value >>> 0);
    };
    Writer.prototype.sfixed32 = Writer.prototype.fixed32;
    Writer.prototype.fixed64 = function write_fixed64(value) {
      var bits = LongBits.from(value);
      return this._push(writeFixed32, 4, bits.lo)._push(writeFixed32, 4, bits.hi);
    };
    Writer.prototype.sfixed64 = Writer.prototype.fixed64;
    Writer.prototype.float = function write_float(value) {
      return this._push(util.float.writeFloatLE, 4, value);
    };
    Writer.prototype.double = function write_double(value) {
      return this._push(util.float.writeDoubleLE, 8, value);
    };
    var writeBytes = util.Array.prototype.set ? function writeBytes_set(val, buf, pos) {
      buf.set(val, pos);
    } : function writeBytes_for(val, buf, pos) {
      for (var i = 0; i < val.length; ++i)
        buf[pos + i] = val[i];
    };
    Writer.prototype.bytes = function write_bytes(value) {
      var len = value.length >>> 0;
      if (!len)
        return this._push(writeByte, 1, 0);
      if (util.isString(value)) {
        var buf = Writer.alloc(len = base64.length(value));
        base64.decode(value, buf, 0);
        value = buf;
      }
      return this.uint32(len)._push(writeBytes, len, value);
    };
    Writer.prototype.string = function write_string(value) {
      var len = utf8.length(value);
      return len ? this.uint32(len)._push(utf8.write, len, value) : this._push(writeByte, 1, 0);
    };
    Writer.prototype.fork = function fork() {
      this.states = new State(this);
      this.head = this.tail = new Op(noop, 0, 0);
      this.len = 0;
      return this;
    };
    Writer.prototype.reset = function reset() {
      if (this.states) {
        this.head = this.states.head;
        this.tail = this.states.tail;
        this.len = this.states.len;
        this.states = this.states.next;
      } else {
        this.head = this.tail = new Op(noop, 0, 0);
        this.len = 0;
      }
      return this;
    };
    Writer.prototype.ldelim = function ldelim() {
      var head = this.head, tail = this.tail, len = this.len;
      this.reset().uint32(len);
      if (len) {
        this.tail.next = head.next;
        this.tail = tail;
        this.len += len;
      }
      return this;
    };
    Writer.prototype.finish = function finish() {
      var head = this.head.next, buf = this.constructor.alloc(this.len), pos = 0;
      while (head) {
        head.fn(head.val, buf, pos);
        pos += head.len;
        head = head.next;
      }
      return buf;
    };
    Writer._configure = function(BufferWriter_) {
      BufferWriter = BufferWriter_;
      Writer.create = create();
      BufferWriter._configure();
    };
  }
});

// node_modules/protobufjs/src/writer_buffer.js
var require_writer_buffer = __commonJS({
  "node_modules/protobufjs/src/writer_buffer.js"(exports2, module2) {
    "use strict";
    module2.exports = BufferWriter;
    var Writer = require_writer();
    (BufferWriter.prototype = Object.create(Writer.prototype)).constructor = BufferWriter;
    var util = require_minimal();
    function BufferWriter() {
      Writer.call(this);
    }
    BufferWriter._configure = function() {
      BufferWriter.alloc = util._Buffer_allocUnsafe;
      BufferWriter.writeBytesBuffer = util.Buffer && util.Buffer.prototype instanceof Uint8Array && util.Buffer.prototype.set.name === "set" ? function writeBytesBuffer_set(val, buf, pos) {
        buf.set(val, pos);
      } : function writeBytesBuffer_copy(val, buf, pos) {
        if (val.copy)
          val.copy(buf, pos, 0, val.length);
        else for (var i = 0; i < val.length; )
          buf[pos++] = val[i++];
      };
    };
    BufferWriter.prototype.bytes = function write_bytes_buffer(value) {
      if (util.isString(value))
        value = util._Buffer_from(value, "base64");
      var len = value.length >>> 0;
      this.uint32(len);
      if (len)
        this._push(BufferWriter.writeBytesBuffer, len, value);
      return this;
    };
    function writeStringBuffer(val, buf, pos) {
      if (val.length < 40)
        util.utf8.write(val, buf, pos);
      else if (buf.utf8Write)
        buf.utf8Write(val, pos);
      else
        buf.write(val, pos);
    }
    BufferWriter.prototype.string = function write_string_buffer(value) {
      var len = util.Buffer.byteLength(value);
      this.uint32(len);
      if (len)
        this._push(writeStringBuffer, len, value);
      return this;
    };
    BufferWriter._configure();
  }
});

// node_modules/protobufjs/src/reader.js
var require_reader = __commonJS({
  "node_modules/protobufjs/src/reader.js"(exports2, module2) {
    "use strict";
    module2.exports = Reader;
    var util = require_minimal();
    var BufferReader;
    var LongBits = util.LongBits;
    var utf8 = util.utf8;
    function indexOutOfRange(reader, writeLength) {
      return RangeError("index out of range: " + reader.pos + " + " + (writeLength || 1) + " > " + reader.len);
    }
    function Reader(buffer) {
      this.buf = buffer;
      this.pos = 0;
      this.len = buffer.length;
    }
    var create_array = typeof Uint8Array !== "undefined" ? function create_typed_array(buffer) {
      if (buffer instanceof Uint8Array || Array.isArray(buffer))
        return new Reader(buffer);
      throw Error("illegal buffer");
    } : function create_array2(buffer) {
      if (Array.isArray(buffer))
        return new Reader(buffer);
      throw Error("illegal buffer");
    };
    var create = function create2() {
      return util.Buffer ? function create_buffer_setup(buffer) {
        return (Reader.create = function create_buffer(buffer2) {
          return util.Buffer.isBuffer(buffer2) ? new BufferReader(buffer2) : create_array(buffer2);
        })(buffer);
      } : create_array;
    };
    Reader.create = create();
    Reader.prototype._slice = util.Array.prototype.subarray || /* istanbul ignore next */
    util.Array.prototype.slice;
    Reader.prototype.uint32 = /* @__PURE__ */ (function read_uint32_setup() {
      var value = 4294967295;
      return function read_uint32() {
        value = (this.buf[this.pos] & 127) >>> 0;
        if (this.buf[this.pos++] < 128) return value;
        value = (value | (this.buf[this.pos] & 127) << 7) >>> 0;
        if (this.buf[this.pos++] < 128) return value;
        value = (value | (this.buf[this.pos] & 127) << 14) >>> 0;
        if (this.buf[this.pos++] < 128) return value;
        value = (value | (this.buf[this.pos] & 127) << 21) >>> 0;
        if (this.buf[this.pos++] < 128) return value;
        value = (value | (this.buf[this.pos] & 15) << 28) >>> 0;
        if (this.buf[this.pos++] < 128) return value;
        if ((this.pos += 5) > this.len) {
          this.pos = this.len;
          throw indexOutOfRange(this, 10);
        }
        return value;
      };
    })();
    Reader.prototype.int32 = function read_int32() {
      return this.uint32() | 0;
    };
    Reader.prototype.sint32 = function read_sint32() {
      var value = this.uint32();
      return value >>> 1 ^ -(value & 1) | 0;
    };
    function readLongVarint() {
      var bits = new LongBits(0, 0);
      var i = 0;
      if (this.len - this.pos > 4) {
        for (; i < 4; ++i) {
          bits.lo = (bits.lo | (this.buf[this.pos] & 127) << i * 7) >>> 0;
          if (this.buf[this.pos++] < 128)
            return bits;
        }
        bits.lo = (bits.lo | (this.buf[this.pos] & 127) << 28) >>> 0;
        bits.hi = (bits.hi | (this.buf[this.pos] & 127) >> 4) >>> 0;
        if (this.buf[this.pos++] < 128)
          return bits;
        i = 0;
      } else {
        for (; i < 3; ++i) {
          if (this.pos >= this.len)
            throw indexOutOfRange(this);
          bits.lo = (bits.lo | (this.buf[this.pos] & 127) << i * 7) >>> 0;
          if (this.buf[this.pos++] < 128)
            return bits;
        }
        bits.lo = (bits.lo | (this.buf[this.pos++] & 127) << i * 7) >>> 0;
        return bits;
      }
      if (this.len - this.pos > 4) {
        for (; i < 5; ++i) {
          bits.hi = (bits.hi | (this.buf[this.pos] & 127) << i * 7 + 3) >>> 0;
          if (this.buf[this.pos++] < 128)
            return bits;
        }
      } else {
        for (; i < 5; ++i) {
          if (this.pos >= this.len)
            throw indexOutOfRange(this);
          bits.hi = (bits.hi | (this.buf[this.pos] & 127) << i * 7 + 3) >>> 0;
          if (this.buf[this.pos++] < 128)
            return bits;
        }
      }
      throw Error("invalid varint encoding");
    }
    Reader.prototype.bool = function read_bool() {
      return this.uint32() !== 0;
    };
    function readFixed32_end(buf, end) {
      return (buf[end - 4] | buf[end - 3] << 8 | buf[end - 2] << 16 | buf[end - 1] << 24) >>> 0;
    }
    Reader.prototype.fixed32 = function read_fixed32() {
      if (this.pos + 4 > this.len)
        throw indexOutOfRange(this, 4);
      return readFixed32_end(this.buf, this.pos += 4);
    };
    Reader.prototype.sfixed32 = function read_sfixed32() {
      if (this.pos + 4 > this.len)
        throw indexOutOfRange(this, 4);
      return readFixed32_end(this.buf, this.pos += 4) | 0;
    };
    function readFixed64() {
      if (this.pos + 8 > this.len)
        throw indexOutOfRange(this, 8);
      return new LongBits(readFixed32_end(this.buf, this.pos += 4), readFixed32_end(this.buf, this.pos += 4));
    }
    Reader.prototype.float = function read_float() {
      if (this.pos + 4 > this.len)
        throw indexOutOfRange(this, 4);
      var value = util.float.readFloatLE(this.buf, this.pos);
      this.pos += 4;
      return value;
    };
    Reader.prototype.double = function read_double() {
      if (this.pos + 8 > this.len)
        throw indexOutOfRange(this, 4);
      var value = util.float.readDoubleLE(this.buf, this.pos);
      this.pos += 8;
      return value;
    };
    Reader.prototype.bytes = function read_bytes() {
      var length = this.uint32(), start = this.pos, end = this.pos + length;
      if (end > this.len)
        throw indexOutOfRange(this, length);
      this.pos += length;
      if (Array.isArray(this.buf))
        return this.buf.slice(start, end);
      if (start === end) {
        var nativeBuffer = util.Buffer;
        return nativeBuffer ? nativeBuffer.alloc(0) : new this.buf.constructor(0);
      }
      return this._slice.call(this.buf, start, end);
    };
    Reader.prototype.string = function read_string() {
      var bytes = this.bytes();
      return utf8.read(bytes, 0, bytes.length);
    };
    Reader.prototype.skip = function skip(length) {
      if (typeof length === "number") {
        if (this.pos + length > this.len)
          throw indexOutOfRange(this, length);
        this.pos += length;
      } else {
        do {
          if (this.pos >= this.len)
            throw indexOutOfRange(this);
        } while (this.buf[this.pos++] & 128);
      }
      return this;
    };
    Reader.prototype.skipType = function(wireType) {
      switch (wireType) {
        case 0:
          this.skip();
          break;
        case 1:
          this.skip(8);
          break;
        case 2:
          this.skip(this.uint32());
          break;
        case 3:
          while ((wireType = this.uint32() & 7) !== 4) {
            this.skipType(wireType);
          }
          break;
        case 5:
          this.skip(4);
          break;
        /* istanbul ignore next */
        default:
          throw Error("invalid wire type " + wireType + " at offset " + this.pos);
      }
      return this;
    };
    Reader._configure = function(BufferReader_) {
      BufferReader = BufferReader_;
      Reader.create = create();
      BufferReader._configure();
      var fn = util.Long ? "toLong" : (
        /* istanbul ignore next */
        "toNumber"
      );
      util.merge(Reader.prototype, {
        int64: function read_int64() {
          return readLongVarint.call(this)[fn](false);
        },
        uint64: function read_uint64() {
          return readLongVarint.call(this)[fn](true);
        },
        sint64: function read_sint64() {
          return readLongVarint.call(this).zzDecode()[fn](false);
        },
        fixed64: function read_fixed64() {
          return readFixed64.call(this)[fn](true);
        },
        sfixed64: function read_sfixed64() {
          return readFixed64.call(this)[fn](false);
        }
      });
    };
  }
});

// node_modules/protobufjs/src/reader_buffer.js
var require_reader_buffer = __commonJS({
  "node_modules/protobufjs/src/reader_buffer.js"(exports2, module2) {
    "use strict";
    module2.exports = BufferReader;
    var Reader = require_reader();
    (BufferReader.prototype = Object.create(Reader.prototype)).constructor = BufferReader;
    var util = require_minimal();
    function BufferReader(buffer) {
      Reader.call(this, buffer);
    }
    BufferReader._configure = function() {
      if (util.Buffer)
        BufferReader.prototype._slice = util.Buffer.prototype.slice;
    };
    BufferReader.prototype.string = function read_string_buffer() {
      var len = this.uint32();
      return this.buf.utf8Slice ? this.buf.utf8Slice(this.pos, this.pos = Math.min(this.pos + len, this.len)) : this.buf.toString("utf-8", this.pos, this.pos = Math.min(this.pos + len, this.len));
    };
    BufferReader._configure();
  }
});

// node_modules/protobufjs/src/rpc/service.js
var require_service = __commonJS({
  "node_modules/protobufjs/src/rpc/service.js"(exports2, module2) {
    "use strict";
    module2.exports = Service;
    var util = require_minimal();
    (Service.prototype = Object.create(util.EventEmitter.prototype)).constructor = Service;
    function Service(rpcImpl, requestDelimited, responseDelimited) {
      if (typeof rpcImpl !== "function")
        throw TypeError("rpcImpl must be a function");
      util.EventEmitter.call(this);
      this.rpcImpl = rpcImpl;
      this.requestDelimited = Boolean(requestDelimited);
      this.responseDelimited = Boolean(responseDelimited);
    }
    Service.prototype.rpcCall = function rpcCall(method, requestCtor, responseCtor, request, callback) {
      if (!request)
        throw TypeError("request must be specified");
      var self2 = this;
      if (!callback)
        return util.asPromise(rpcCall, self2, method, requestCtor, responseCtor, request);
      if (!self2.rpcImpl) {
        setTimeout(function() {
          callback(Error("already ended"));
        }, 0);
        return void 0;
      }
      try {
        return self2.rpcImpl(
          method,
          requestCtor[self2.requestDelimited ? "encodeDelimited" : "encode"](request).finish(),
          function rpcCallback(err, response) {
            if (err) {
              self2.emit("error", err, method);
              return callback(err);
            }
            if (response === null) {
              self2.end(
                /* endedByRPC */
                true
              );
              return void 0;
            }
            if (!(response instanceof responseCtor)) {
              try {
                response = responseCtor[self2.responseDelimited ? "decodeDelimited" : "decode"](response);
              } catch (err2) {
                self2.emit("error", err2, method);
                return callback(err2);
              }
            }
            self2.emit("data", response, method);
            return callback(null, response);
          }
        );
      } catch (err) {
        self2.emit("error", err, method);
        setTimeout(function() {
          callback(err);
        }, 0);
        return void 0;
      }
    };
    Service.prototype.end = function end(endedByRPC) {
      if (this.rpcImpl) {
        if (!endedByRPC)
          this.rpcImpl(null, null, null);
        this.rpcImpl = null;
        this.emit("end").off();
      }
      return this;
    };
  }
});

// node_modules/protobufjs/src/rpc.js
var require_rpc = __commonJS({
  "node_modules/protobufjs/src/rpc.js"(exports2) {
    "use strict";
    var rpc = exports2;
    rpc.Service = require_service();
  }
});

// node_modules/protobufjs/src/roots.js
var require_roots = __commonJS({
  "node_modules/protobufjs/src/roots.js"(exports2, module2) {
    "use strict";
    module2.exports = {};
  }
});

// node_modules/protobufjs/src/index-minimal.js
var require_index_minimal = __commonJS({
  "node_modules/protobufjs/src/index-minimal.js"(exports2) {
    "use strict";
    var protobuf = exports2;
    protobuf.build = "minimal";
    protobuf.Writer = require_writer();
    protobuf.BufferWriter = require_writer_buffer();
    protobuf.Reader = require_reader();
    protobuf.BufferReader = require_reader_buffer();
    protobuf.util = require_minimal();
    protobuf.rpc = require_rpc();
    protobuf.roots = require_roots();
    protobuf.configure = configure;
    function configure() {
      protobuf.util._configure();
      protobuf.Writer._configure(protobuf.BufferWriter);
      protobuf.Reader._configure(protobuf.BufferReader);
    }
    configure();
  }
});

// node_modules/@protobufjs/codegen/index.js
var require_codegen = __commonJS({
  "node_modules/@protobufjs/codegen/index.js"(exports2, module2) {
    "use strict";
    module2.exports = codegen;
    function codegen(functionParams, functionName) {
      if (typeof functionParams === "string") {
        functionName = functionParams;
        functionParams = void 0;
      }
      var body = [];
      function Codegen(formatStringOrScope) {
        if (typeof formatStringOrScope !== "string") {
          var source = toString();
          if (codegen.verbose)
            console.log("codegen: " + source);
          source = "return " + source;
          if (formatStringOrScope) {
            var scopeKeys = Object.keys(formatStringOrScope), scopeParams = new Array(scopeKeys.length + 1), scopeValues = new Array(scopeKeys.length), scopeOffset = 0;
            while (scopeOffset < scopeKeys.length) {
              scopeParams[scopeOffset] = scopeKeys[scopeOffset];
              scopeValues[scopeOffset] = formatStringOrScope[scopeKeys[scopeOffset++]];
            }
            scopeParams[scopeOffset] = source;
            return Function.apply(null, scopeParams).apply(null, scopeValues);
          }
          return Function(source)();
        }
        var formatParams = new Array(arguments.length - 1), formatOffset = 0;
        while (formatOffset < formatParams.length)
          formatParams[formatOffset] = arguments[++formatOffset];
        formatOffset = 0;
        formatStringOrScope = formatStringOrScope.replace(/%([%dfijs])/g, function replace($0, $1) {
          var value = formatParams[formatOffset++];
          switch ($1) {
            case "d":
            case "f":
              return String(Number(value));
            case "i":
              return String(Math.floor(value));
            case "j":
              return JSON.stringify(value);
            case "s":
              return String(value);
          }
          return "%";
        });
        if (formatOffset !== formatParams.length)
          throw Error("parameter count mismatch");
        body.push(formatStringOrScope);
        return Codegen;
      }
      function toString(functionNameOverride) {
        return "function " + (functionNameOverride || functionName || "") + "(" + (functionParams && functionParams.join(",") || "") + "){\n  " + body.join("\n  ") + "\n}";
      }
      Codegen.toString = toString;
      return Codegen;
    }
    codegen.verbose = false;
  }
});

// node_modules/@protobufjs/fetch/index.js
var require_fetch = __commonJS({
  "node_modules/@protobufjs/fetch/index.js"(exports2, module2) {
    "use strict";
    module2.exports = fetch;
    var asPromise = require_aspromise();
    var inquire2 = require_inquire();
    var fs2 = inquire2("fs");
    function fetch(filename, options, callback) {
      if (typeof options === "function") {
        callback = options;
        options = {};
      } else if (!options)
        options = {};
      if (!callback)
        return asPromise(fetch, this, filename, options);
      if (!options.xhr && fs2 && fs2.readFile)
        return fs2.readFile(filename, function fetchReadFileCallback(err, contents) {
          return err && typeof XMLHttpRequest !== "undefined" ? fetch.xhr(filename, options, callback) : err ? callback(err) : callback(null, options.binary ? contents : contents.toString("utf8"));
        });
      return fetch.xhr(filename, options, callback);
    }
    fetch.xhr = function fetch_xhr(filename, options, callback) {
      var xhr = new XMLHttpRequest();
      xhr.onreadystatechange = function fetchOnReadyStateChange() {
        if (xhr.readyState !== 4)
          return void 0;
        if (xhr.status !== 0 && xhr.status !== 200)
          return callback(Error("status " + xhr.status));
        if (options.binary) {
          var buffer = xhr.response;
          if (!buffer) {
            buffer = [];
            for (var i = 0; i < xhr.responseText.length; ++i)
              buffer.push(xhr.responseText.charCodeAt(i) & 255);
          }
          return callback(null, typeof Uint8Array !== "undefined" ? new Uint8Array(buffer) : buffer);
        }
        return callback(null, xhr.responseText);
      };
      if (options.binary) {
        if ("overrideMimeType" in xhr)
          xhr.overrideMimeType("text/plain; charset=x-user-defined");
        xhr.responseType = "arraybuffer";
      }
      xhr.open("GET", filename);
      xhr.send();
    };
  }
});

// node_modules/@protobufjs/path/index.js
var require_path = __commonJS({
  "node_modules/@protobufjs/path/index.js"(exports2) {
    "use strict";
    var path2 = exports2;
    var isAbsolute = (
      /**
       * Tests if the specified path is absolute.
       * @param {string} path Path to test
       * @returns {boolean} `true` if path is absolute
       */
      path2.isAbsolute = function isAbsolute2(path3) {
        return /^(?:\/|\w+:)/.test(path3);
      }
    );
    var normalize = (
      /**
       * Normalizes the specified path.
       * @param {string} path Path to normalize
       * @returns {string} Normalized path
       */
      path2.normalize = function normalize2(path3) {
        path3 = path3.replace(/\\/g, "/").replace(/\/{2,}/g, "/");
        var parts = path3.split("/"), absolute = isAbsolute(path3), prefix = "";
        if (absolute)
          prefix = parts.shift() + "/";
        for (var i = 0; i < parts.length; ) {
          if (parts[i] === "..") {
            if (i > 0 && parts[i - 1] !== "..")
              parts.splice(--i, 2);
            else if (absolute)
              parts.splice(i, 1);
            else
              ++i;
          } else if (parts[i] === ".")
            parts.splice(i, 1);
          else
            ++i;
        }
        return prefix + parts.join("/");
      }
    );
    path2.resolve = function resolve(originPath, includePath, alreadyNormalized) {
      if (!alreadyNormalized)
        includePath = normalize(includePath);
      if (isAbsolute(includePath))
        return includePath;
      if (!alreadyNormalized)
        originPath = normalize(originPath);
      return (originPath = originPath.replace(/(?:\/|^)[^/]+$/, "")).length ? normalize(originPath + "/" + includePath) : includePath;
    };
  }
});

// node_modules/protobufjs/src/namespace.js
var require_namespace = __commonJS({
  "node_modules/protobufjs/src/namespace.js"(exports2, module2) {
    "use strict";
    module2.exports = Namespace;
    var ReflectionObject = require_object();
    ((Namespace.prototype = Object.create(ReflectionObject.prototype)).constructor = Namespace).className = "Namespace";
    var Field = require_field();
    var util = require_util();
    var OneOf = require_oneof();
    var Type;
    var Service;
    var Enum;
    Namespace.fromJSON = function fromJSON(name, json) {
      return new Namespace(name, json.options).addJSON(json.nested);
    };
    function arrayToJSON(array, toJSONOptions) {
      if (!(array && array.length))
        return void 0;
      var obj = {};
      for (var i = 0; i < array.length; ++i)
        obj[array[i].name] = array[i].toJSON(toJSONOptions);
      return obj;
    }
    Namespace.arrayToJSON = arrayToJSON;
    Namespace.isReservedId = function isReservedId(reserved, id) {
      if (reserved) {
        for (var i = 0; i < reserved.length; ++i)
          if (typeof reserved[i] !== "string" && reserved[i][0] <= id && reserved[i][1] > id)
            return true;
      }
      return false;
    };
    Namespace.isReservedName = function isReservedName(reserved, name) {
      if (reserved) {
        for (var i = 0; i < reserved.length; ++i)
          if (reserved[i] === name)
            return true;
      }
      return false;
    };
    function Namespace(name, options) {
      ReflectionObject.call(this, name, options);
      this.nested = void 0;
      this._nestedArray = null;
      this._lookupCache = {};
      this._needsRecursiveFeatureResolution = true;
      this._needsRecursiveResolve = true;
    }
    function clearCache(namespace) {
      namespace._nestedArray = null;
      namespace._lookupCache = {};
      var parent = namespace;
      while (parent = parent.parent) {
        parent._lookupCache = {};
      }
      return namespace;
    }
    Object.defineProperty(Namespace.prototype, "nestedArray", {
      get: function() {
        return this._nestedArray || (this._nestedArray = util.toArray(this.nested));
      }
    });
    Namespace.prototype.toJSON = function toJSON(toJSONOptions) {
      return util.toObject([
        "options",
        this.options,
        "nested",
        arrayToJSON(this.nestedArray, toJSONOptions)
      ]);
    };
    Namespace.prototype.addJSON = function addJSON(nestedJson) {
      var ns = this;
      if (nestedJson) {
        for (var names = Object.keys(nestedJson), i = 0, nested; i < names.length; ++i) {
          nested = nestedJson[names[i]];
          ns.add(
            // most to least likely
            (nested.fields !== void 0 ? Type.fromJSON : nested.values !== void 0 ? Enum.fromJSON : nested.methods !== void 0 ? Service.fromJSON : nested.id !== void 0 ? Field.fromJSON : Namespace.fromJSON)(names[i], nested)
          );
        }
      }
      return this;
    };
    Namespace.prototype.get = function get(name) {
      return this.nested && this.nested[name] || null;
    };
    Namespace.prototype.getEnum = function getEnum(name) {
      if (this.nested && this.nested[name] instanceof Enum)
        return this.nested[name].values;
      throw Error("no such enum: " + name);
    };
    Namespace.prototype.add = function add(object) {
      if (!(object instanceof Field && object.extend !== void 0 || object instanceof Type || object instanceof OneOf || object instanceof Enum || object instanceof Service || object instanceof Namespace))
        throw TypeError("object must be a valid nested object");
      if (!this.nested)
        this.nested = {};
      else {
        var prev = this.get(object.name);
        if (prev) {
          if (prev instanceof Namespace && object instanceof Namespace && !(prev instanceof Type || prev instanceof Service)) {
            var nested = prev.nestedArray;
            for (var i = 0; i < nested.length; ++i)
              object.add(nested[i]);
            this.remove(prev);
            if (!this.nested)
              this.nested = {};
            object.setOptions(prev.options, true);
          } else
            throw Error("duplicate name '" + object.name + "' in " + this);
        }
      }
      this.nested[object.name] = object;
      if (!(this instanceof Type || this instanceof Service || this instanceof Enum || this instanceof Field)) {
        if (!object._edition) {
          object._edition = object._defaultEdition;
        }
      }
      this._needsRecursiveFeatureResolution = true;
      this._needsRecursiveResolve = true;
      var parent = this;
      while (parent = parent.parent) {
        parent._needsRecursiveFeatureResolution = true;
        parent._needsRecursiveResolve = true;
      }
      object.onAdd(this);
      return clearCache(this);
    };
    Namespace.prototype.remove = function remove(object) {
      if (!(object instanceof ReflectionObject))
        throw TypeError("object must be a ReflectionObject");
      if (object.parent !== this)
        throw Error(object + " is not a member of " + this);
      delete this.nested[object.name];
      if (!Object.keys(this.nested).length)
        this.nested = void 0;
      object.onRemove(this);
      return clearCache(this);
    };
    Namespace.prototype.define = function define(path2, json) {
      if (util.isString(path2))
        path2 = path2.split(".");
      else if (!Array.isArray(path2))
        throw TypeError("illegal path");
      if (path2 && path2.length && path2[0] === "")
        throw Error("path must be relative");
      var ptr = this;
      while (path2.length > 0) {
        var part = path2.shift();
        if (ptr.nested && ptr.nested[part]) {
          ptr = ptr.nested[part];
          if (!(ptr instanceof Namespace))
            throw Error("path conflicts with non-namespace objects");
        } else
          ptr.add(ptr = new Namespace(part));
      }
      if (json)
        ptr.addJSON(json);
      return ptr;
    };
    Namespace.prototype.resolveAll = function resolveAll() {
      if (!this._needsRecursiveResolve) return this;
      this._resolveFeaturesRecursive(this._edition);
      var nested = this.nestedArray, i = 0;
      this.resolve();
      while (i < nested.length)
        if (nested[i] instanceof Namespace)
          nested[i++].resolveAll();
        else
          nested[i++].resolve();
      this._needsRecursiveResolve = false;
      return this;
    };
    Namespace.prototype._resolveFeaturesRecursive = function _resolveFeaturesRecursive(edition) {
      if (!this._needsRecursiveFeatureResolution) return this;
      this._needsRecursiveFeatureResolution = false;
      edition = this._edition || edition;
      ReflectionObject.prototype._resolveFeaturesRecursive.call(this, edition);
      this.nestedArray.forEach((nested) => {
        nested._resolveFeaturesRecursive(edition);
      });
      return this;
    };
    Namespace.prototype.lookup = function lookup(path2, filterTypes, parentAlreadyChecked) {
      if (typeof filterTypes === "boolean") {
        parentAlreadyChecked = filterTypes;
        filterTypes = void 0;
      } else if (filterTypes && !Array.isArray(filterTypes))
        filterTypes = [filterTypes];
      if (util.isString(path2) && path2.length) {
        if (path2 === ".")
          return this.root;
        path2 = path2.split(".");
      } else if (!path2.length)
        return this;
      var flatPath = path2.join(".");
      if (path2[0] === "")
        return this.root.lookup(path2.slice(1), filterTypes);
      var found = this.root._fullyQualifiedObjects && this.root._fullyQualifiedObjects["." + flatPath];
      if (found && (!filterTypes || filterTypes.indexOf(found.constructor) > -1)) {
        return found;
      }
      found = this._lookupImpl(path2, flatPath);
      if (found && (!filterTypes || filterTypes.indexOf(found.constructor) > -1)) {
        return found;
      }
      if (parentAlreadyChecked)
        return null;
      var current = this;
      while (current.parent) {
        found = current.parent._lookupImpl(path2, flatPath);
        if (found && (!filterTypes || filterTypes.indexOf(found.constructor) > -1)) {
          return found;
        }
        current = current.parent;
      }
      return null;
    };
    Namespace.prototype._lookupImpl = function lookup(path2, flatPath) {
      if (Object.prototype.hasOwnProperty.call(this._lookupCache, flatPath)) {
        return this._lookupCache[flatPath];
      }
      var found = this.get(path2[0]);
      var exact = null;
      if (found) {
        if (path2.length === 1) {
          exact = found;
        } else if (found instanceof Namespace) {
          path2 = path2.slice(1);
          exact = found._lookupImpl(path2, path2.join("."));
        }
      } else {
        for (var i = 0; i < this.nestedArray.length; ++i)
          if (this._nestedArray[i] instanceof Namespace && (found = this._nestedArray[i]._lookupImpl(path2, flatPath)))
            exact = found;
      }
      this._lookupCache[flatPath] = exact;
      return exact;
    };
    Namespace.prototype.lookupType = function lookupType(path2) {
      var found = this.lookup(path2, [Type]);
      if (!found)
        throw Error("no such type: " + path2);
      return found;
    };
    Namespace.prototype.lookupEnum = function lookupEnum(path2) {
      var found = this.lookup(path2, [Enum]);
      if (!found)
        throw Error("no such Enum '" + path2 + "' in " + this);
      return found;
    };
    Namespace.prototype.lookupTypeOrEnum = function lookupTypeOrEnum(path2) {
      var found = this.lookup(path2, [Type, Enum]);
      if (!found)
        throw Error("no such Type or Enum '" + path2 + "' in " + this);
      return found;
    };
    Namespace.prototype.lookupService = function lookupService(path2) {
      var found = this.lookup(path2, [Service]);
      if (!found)
        throw Error("no such Service '" + path2 + "' in " + this);
      return found;
    };
    Namespace._configure = function(Type_, Service_, Enum_) {
      Type = Type_;
      Service = Service_;
      Enum = Enum_;
    };
  }
});

// node_modules/protobufjs/src/mapfield.js
var require_mapfield = __commonJS({
  "node_modules/protobufjs/src/mapfield.js"(exports2, module2) {
    "use strict";
    module2.exports = MapField;
    var Field = require_field();
    ((MapField.prototype = Object.create(Field.prototype)).constructor = MapField).className = "MapField";
    var types = require_types();
    var util = require_util();
    function MapField(name, id, keyType, type, options, comment) {
      Field.call(this, name, id, type, void 0, void 0, options, comment);
      if (!util.isString(keyType))
        throw TypeError("keyType must be a string");
      this.keyType = keyType;
      this.resolvedKeyType = null;
      this.map = true;
    }
    MapField.fromJSON = function fromJSON(name, json) {
      return new MapField(name, json.id, json.keyType, json.type, json.options, json.comment);
    };
    MapField.prototype.toJSON = function toJSON(toJSONOptions) {
      var keepComments = toJSONOptions ? Boolean(toJSONOptions.keepComments) : false;
      return util.toObject([
        "keyType",
        this.keyType,
        "type",
        this.type,
        "id",
        this.id,
        "extend",
        this.extend,
        "options",
        this.options,
        "comment",
        keepComments ? this.comment : void 0
      ]);
    };
    MapField.prototype.resolve = function resolve() {
      if (this.resolved)
        return this;
      if (types.mapKey[this.keyType] === void 0)
        throw Error("invalid key type: " + this.keyType);
      return Field.prototype.resolve.call(this);
    };
    MapField.d = function decorateMapField(fieldId, fieldKeyType, fieldValueType) {
      if (typeof fieldValueType === "function")
        fieldValueType = util.decorateType(fieldValueType).name;
      else if (fieldValueType && typeof fieldValueType === "object")
        fieldValueType = util.decorateEnum(fieldValueType).name;
      return function mapFieldDecorator(prototype, fieldName) {
        util.decorateType(prototype.constructor).add(new MapField(fieldName, fieldId, fieldKeyType, fieldValueType));
      };
    };
  }
});

// node_modules/protobufjs/src/method.js
var require_method = __commonJS({
  "node_modules/protobufjs/src/method.js"(exports2, module2) {
    "use strict";
    module2.exports = Method;
    var ReflectionObject = require_object();
    ((Method.prototype = Object.create(ReflectionObject.prototype)).constructor = Method).className = "Method";
    var util = require_util();
    function Method(name, type, requestType, responseType, requestStream, responseStream, options, comment, parsedOptions) {
      if (util.isObject(requestStream)) {
        options = requestStream;
        requestStream = responseStream = void 0;
      } else if (util.isObject(responseStream)) {
        options = responseStream;
        responseStream = void 0;
      }
      if (!(type === void 0 || util.isString(type)))
        throw TypeError("type must be a string");
      if (!util.isString(requestType))
        throw TypeError("requestType must be a string");
      if (!util.isString(responseType))
        throw TypeError("responseType must be a string");
      ReflectionObject.call(this, name, options);
      this.type = type || "rpc";
      this.requestType = requestType;
      this.requestStream = requestStream ? true : void 0;
      this.responseType = responseType;
      this.responseStream = responseStream ? true : void 0;
      this.resolvedRequestType = null;
      this.resolvedResponseType = null;
      this.comment = comment;
      this.parsedOptions = parsedOptions;
    }
    Method.fromJSON = function fromJSON(name, json) {
      return new Method(name, json.type, json.requestType, json.responseType, json.requestStream, json.responseStream, json.options, json.comment, json.parsedOptions);
    };
    Method.prototype.toJSON = function toJSON(toJSONOptions) {
      var keepComments = toJSONOptions ? Boolean(toJSONOptions.keepComments) : false;
      return util.toObject([
        "type",
        this.type !== "rpc" && /* istanbul ignore next */
        this.type || void 0,
        "requestType",
        this.requestType,
        "requestStream",
        this.requestStream,
        "responseType",
        this.responseType,
        "responseStream",
        this.responseStream,
        "options",
        this.options,
        "comment",
        keepComments ? this.comment : void 0,
        "parsedOptions",
        this.parsedOptions
      ]);
    };
    Method.prototype.resolve = function resolve() {
      if (this.resolved)
        return this;
      this.resolvedRequestType = this.parent.lookupType(this.requestType);
      this.resolvedResponseType = this.parent.lookupType(this.responseType);
      return ReflectionObject.prototype.resolve.call(this);
    };
  }
});

// node_modules/protobufjs/src/service.js
var require_service2 = __commonJS({
  "node_modules/protobufjs/src/service.js"(exports2, module2) {
    "use strict";
    module2.exports = Service;
    var Namespace = require_namespace();
    ((Service.prototype = Object.create(Namespace.prototype)).constructor = Service).className = "Service";
    var Method = require_method();
    var util = require_util();
    var rpc = require_rpc();
    function Service(name, options) {
      Namespace.call(this, name, options);
      this.methods = {};
      this._methodsArray = null;
    }
    Service.fromJSON = function fromJSON(name, json) {
      var service = new Service(name, json.options);
      if (json.methods)
        for (var names = Object.keys(json.methods), i = 0; i < names.length; ++i)
          service.add(Method.fromJSON(names[i], json.methods[names[i]]));
      if (json.nested)
        service.addJSON(json.nested);
      if (json.edition)
        service._edition = json.edition;
      service.comment = json.comment;
      service._defaultEdition = "proto3";
      return service;
    };
    Service.prototype.toJSON = function toJSON(toJSONOptions) {
      var inherited = Namespace.prototype.toJSON.call(this, toJSONOptions);
      var keepComments = toJSONOptions ? Boolean(toJSONOptions.keepComments) : false;
      return util.toObject([
        "edition",
        this._editionToJSON(),
        "options",
        inherited && inherited.options || void 0,
        "methods",
        Namespace.arrayToJSON(this.methodsArray, toJSONOptions) || /* istanbul ignore next */
        {},
        "nested",
        inherited && inherited.nested || void 0,
        "comment",
        keepComments ? this.comment : void 0
      ]);
    };
    Object.defineProperty(Service.prototype, "methodsArray", {
      get: function() {
        return this._methodsArray || (this._methodsArray = util.toArray(this.methods));
      }
    });
    function clearCache(service) {
      service._methodsArray = null;
      return service;
    }
    Service.prototype.get = function get(name) {
      return this.methods[name] || Namespace.prototype.get.call(this, name);
    };
    Service.prototype.resolveAll = function resolveAll() {
      if (!this._needsRecursiveResolve) return this;
      Namespace.prototype.resolve.call(this);
      var methods = this.methodsArray;
      for (var i = 0; i < methods.length; ++i)
        methods[i].resolve();
      return this;
    };
    Service.prototype._resolveFeaturesRecursive = function _resolveFeaturesRecursive(edition) {
      if (!this._needsRecursiveFeatureResolution) return this;
      edition = this._edition || edition;
      Namespace.prototype._resolveFeaturesRecursive.call(this, edition);
      this.methodsArray.forEach((method) => {
        method._resolveFeaturesRecursive(edition);
      });
      return this;
    };
    Service.prototype.add = function add(object) {
      if (this.get(object.name))
        throw Error("duplicate name '" + object.name + "' in " + this);
      if (object instanceof Method) {
        this.methods[object.name] = object;
        object.parent = this;
        return clearCache(this);
      }
      return Namespace.prototype.add.call(this, object);
    };
    Service.prototype.remove = function remove(object) {
      if (object instanceof Method) {
        if (this.methods[object.name] !== object)
          throw Error(object + " is not a member of " + this);
        delete this.methods[object.name];
        object.parent = null;
        return clearCache(this);
      }
      return Namespace.prototype.remove.call(this, object);
    };
    Service.prototype.create = function create(rpcImpl, requestDelimited, responseDelimited) {
      var rpcService = new rpc.Service(rpcImpl, requestDelimited, responseDelimited);
      for (var i = 0, method; i < /* initializes */
      this.methodsArray.length; ++i) {
        var methodName = util.lcFirst((method = this._methodsArray[i]).resolve().name).replace(/[^$\w_]/g, "");
        rpcService[methodName] = util.codegen(["r", "c"], util.isReserved(methodName) ? methodName + "_" : methodName)("return this.rpcCall(m,q,s,r,c)")({
          m: method,
          q: method.resolvedRequestType.ctor,
          s: method.resolvedResponseType.ctor
        });
      }
      return rpcService;
    };
  }
});

// node_modules/protobufjs/src/message.js
var require_message = __commonJS({
  "node_modules/protobufjs/src/message.js"(exports2, module2) {
    "use strict";
    module2.exports = Message;
    var util = require_minimal();
    function Message(properties) {
      if (properties)
        for (var keys = Object.keys(properties), i = 0; i < keys.length; ++i)
          this[keys[i]] = properties[keys[i]];
    }
    Message.create = function create(properties) {
      return this.$type.create(properties);
    };
    Message.encode = function encode(message, writer) {
      return this.$type.encode(message, writer);
    };
    Message.encodeDelimited = function encodeDelimited(message, writer) {
      return this.$type.encodeDelimited(message, writer);
    };
    Message.decode = function decode(reader) {
      return this.$type.decode(reader);
    };
    Message.decodeDelimited = function decodeDelimited(reader) {
      return this.$type.decodeDelimited(reader);
    };
    Message.verify = function verify(message) {
      return this.$type.verify(message);
    };
    Message.fromObject = function fromObject(object) {
      return this.$type.fromObject(object);
    };
    Message.toObject = function toObject(message, options) {
      return this.$type.toObject(message, options);
    };
    Message.prototype.toJSON = function toJSON() {
      return this.$type.toObject(this, util.toJSONOptions);
    };
  }
});

// node_modules/protobufjs/src/decoder.js
var require_decoder = __commonJS({
  "node_modules/protobufjs/src/decoder.js"(exports2, module2) {
    "use strict";
    module2.exports = decoder;
    var Enum = require_enum();
    var types = require_types();
    var util = require_util();
    function missing(field) {
      return "missing required '" + field.name + "'";
    }
    function decoder(mtype) {
      var gen = util.codegen(["r", "l", "e"], mtype.name + "$decode")("if(!(r instanceof Reader))")("r=Reader.create(r)")("var c=l===undefined?r.len:r.pos+l,m=new this.ctor" + (mtype.fieldsArray.filter(function(field2) {
        return field2.map;
      }).length ? ",k,value" : ""))("while(r.pos<c){")("var t=r.uint32()")("if(t===e)")("break")("switch(t>>>3){");
      var i = 0;
      for (; i < /* initializes */
      mtype.fieldsArray.length; ++i) {
        var field = mtype._fieldsArray[i].resolve(), type = field.resolvedType instanceof Enum ? "int32" : field.type, ref = "m" + util.safeProp(field.name);
        gen("case %i: {", field.id);
        if (field.map) {
          gen("if(%s===util.emptyObject)", ref)("%s={}", ref)("var c2 = r.uint32()+r.pos");
          if (types.defaults[field.keyType] !== void 0) gen("k=%j", types.defaults[field.keyType]);
          else gen("k=null");
          if (types.defaults[type] !== void 0) gen("value=%j", types.defaults[type]);
          else gen("value=null");
          gen("while(r.pos<c2){")("var tag2=r.uint32()")("switch(tag2>>>3){")("case 1: k=r.%s(); break", field.keyType)("case 2:");
          if (types.basic[type] === void 0) gen("value=types[%i].decode(r,r.uint32())", i);
          else gen("value=r.%s()", type);
          gen("break")("default:")("r.skipType(tag2&7)")("break")("}")("}");
          if (types.long[field.keyType] !== void 0) gen('%s[typeof k==="object"?util.longToHash(k):k]=value', ref);
          else gen("%s[k]=value", ref);
        } else if (field.repeated) {
          gen("if(!(%s&&%s.length))", ref, ref)("%s=[]", ref);
          if (types.packed[type] !== void 0) gen("if((t&7)===2){")("var c2=r.uint32()+r.pos")("while(r.pos<c2)")("%s.push(r.%s())", ref, type)("}else");
          if (types.basic[type] === void 0) gen(field.delimited ? "%s.push(types[%i].decode(r,undefined,((t&~7)|4)))" : "%s.push(types[%i].decode(r,r.uint32()))", ref, i);
          else gen("%s.push(r.%s())", ref, type);
        } else if (types.basic[type] === void 0) gen(field.delimited ? "%s=types[%i].decode(r,undefined,((t&~7)|4))" : "%s=types[%i].decode(r,r.uint32())", ref, i);
        else gen("%s=r.%s()", ref, type);
        gen("break")("}");
      }
      gen("default:")("r.skipType(t&7)")("break")("}")("}");
      for (i = 0; i < mtype._fieldsArray.length; ++i) {
        var rfield = mtype._fieldsArray[i];
        if (rfield.required) gen("if(!m.hasOwnProperty(%j))", rfield.name)("throw util.ProtocolError(%j,{instance:m})", missing(rfield));
      }
      return gen("return m");
    }
  }
});

// node_modules/protobufjs/src/verifier.js
var require_verifier = __commonJS({
  "node_modules/protobufjs/src/verifier.js"(exports2, module2) {
    "use strict";
    module2.exports = verifier;
    var Enum = require_enum();
    var util = require_util();
    function invalid(field, expected) {
      return field.name + ": " + expected + (field.repeated && expected !== "array" ? "[]" : field.map && expected !== "object" ? "{k:" + field.keyType + "}" : "") + " expected";
    }
    function genVerifyValue(gen, field, fieldIndex, ref) {
      if (field.resolvedType) {
        if (field.resolvedType instanceof Enum) {
          gen("switch(%s){", ref)("default:")("return%j", invalid(field, "enum value"));
          for (var keys = Object.keys(field.resolvedType.values), j = 0; j < keys.length; ++j) gen("case %i:", field.resolvedType.values[keys[j]]);
          gen("break")("}");
        } else {
          gen("{")("var e=types[%i].verify(%s);", fieldIndex, ref)("if(e)")("return%j+e", field.name + ".")("}");
        }
      } else {
        switch (field.type) {
          case "int32":
          case "uint32":
          case "sint32":
          case "fixed32":
          case "sfixed32":
            gen("if(!util.isInteger(%s))", ref)("return%j", invalid(field, "integer"));
            break;
          case "int64":
          case "uint64":
          case "sint64":
          case "fixed64":
          case "sfixed64":
            gen("if(!util.isInteger(%s)&&!(%s&&util.isInteger(%s.low)&&util.isInteger(%s.high)))", ref, ref, ref, ref)("return%j", invalid(field, "integer|Long"));
            break;
          case "float":
          case "double":
            gen('if(typeof %s!=="number")', ref)("return%j", invalid(field, "number"));
            break;
          case "bool":
            gen('if(typeof %s!=="boolean")', ref)("return%j", invalid(field, "boolean"));
            break;
          case "string":
            gen("if(!util.isString(%s))", ref)("return%j", invalid(field, "string"));
            break;
          case "bytes":
            gen('if(!(%s&&typeof %s.length==="number"||util.isString(%s)))', ref, ref, ref)("return%j", invalid(field, "buffer"));
            break;
        }
      }
      return gen;
    }
    function genVerifyKey(gen, field, ref) {
      switch (field.keyType) {
        case "int32":
        case "uint32":
        case "sint32":
        case "fixed32":
        case "sfixed32":
          gen("if(!util.key32Re.test(%s))", ref)("return%j", invalid(field, "integer key"));
          break;
        case "int64":
        case "uint64":
        case "sint64":
        case "fixed64":
        case "sfixed64":
          gen("if(!util.key64Re.test(%s))", ref)("return%j", invalid(field, "integer|Long key"));
          break;
        case "bool":
          gen("if(!util.key2Re.test(%s))", ref)("return%j", invalid(field, "boolean key"));
          break;
      }
      return gen;
    }
    function verifier(mtype) {
      var gen = util.codegen(["m"], mtype.name + "$verify")('if(typeof m!=="object"||m===null)')("return%j", "object expected");
      var oneofs = mtype.oneofsArray, seenFirstField = {};
      if (oneofs.length) gen("var p={}");
      for (var i = 0; i < /* initializes */
      mtype.fieldsArray.length; ++i) {
        var field = mtype._fieldsArray[i].resolve(), ref = "m" + util.safeProp(field.name);
        if (field.optional) gen("if(%s!=null&&m.hasOwnProperty(%j)){", ref, field.name);
        if (field.map) {
          gen("if(!util.isObject(%s))", ref)("return%j", invalid(field, "object"))("var k=Object.keys(%s)", ref)("for(var i=0;i<k.length;++i){");
          genVerifyKey(gen, field, "k[i]");
          genVerifyValue(gen, field, i, ref + "[k[i]]")("}");
        } else if (field.repeated) {
          gen("if(!Array.isArray(%s))", ref)("return%j", invalid(field, "array"))("for(var i=0;i<%s.length;++i){", ref);
          genVerifyValue(gen, field, i, ref + "[i]")("}");
        } else {
          if (field.partOf) {
            var oneofProp = util.safeProp(field.partOf.name);
            if (seenFirstField[field.partOf.name] === 1) gen("if(p%s===1)", oneofProp)("return%j", field.partOf.name + ": multiple values");
            seenFirstField[field.partOf.name] = 1;
            gen("p%s=1", oneofProp);
          }
          genVerifyValue(gen, field, i, ref);
        }
        if (field.optional) gen("}");
      }
      return gen("return null");
    }
  }
});

// node_modules/protobufjs/src/converter.js
var require_converter = __commonJS({
  "node_modules/protobufjs/src/converter.js"(exports2) {
    "use strict";
    var converter = exports2;
    var Enum = require_enum();
    var util = require_util();
    function genValuePartial_fromObject(gen, field, fieldIndex, prop) {
      var defaultAlreadyEmitted = false;
      if (field.resolvedType) {
        if (field.resolvedType instanceof Enum) {
          gen("switch(d%s){", prop);
          for (var values = field.resolvedType.values, keys = Object.keys(values), i = 0; i < keys.length; ++i) {
            if (values[keys[i]] === field.typeDefault && !defaultAlreadyEmitted) {
              gen("default:")('if(typeof(d%s)==="number"){m%s=d%s;break}', prop, prop, prop);
              if (!field.repeated) gen("break");
              defaultAlreadyEmitted = true;
            }
            gen("case%j:", keys[i])("case %i:", values[keys[i]])("m%s=%j", prop, values[keys[i]])("break");
          }
          gen("}");
        } else gen('if(typeof d%s!=="object")', prop)("throw TypeError(%j)", field.fullName + ": object expected")("m%s=types[%i].fromObject(d%s)", prop, fieldIndex, prop);
      } else {
        var isUnsigned = false;
        switch (field.type) {
          case "double":
          case "float":
            gen("m%s=Number(d%s)", prop, prop);
            break;
          case "uint32":
          case "fixed32":
            gen("m%s=d%s>>>0", prop, prop);
            break;
          case "int32":
          case "sint32":
          case "sfixed32":
            gen("m%s=d%s|0", prop, prop);
            break;
          case "uint64":
            isUnsigned = true;
          // eslint-disable-next-line no-fallthrough
          case "int64":
          case "sint64":
          case "fixed64":
          case "sfixed64":
            gen("if(util.Long)")("(m%s=util.Long.fromValue(d%s)).unsigned=%j", prop, prop, isUnsigned)('else if(typeof d%s==="string")', prop)("m%s=parseInt(d%s,10)", prop, prop)('else if(typeof d%s==="number")', prop)("m%s=d%s", prop, prop)('else if(typeof d%s==="object")', prop)("m%s=new util.LongBits(d%s.low>>>0,d%s.high>>>0).toNumber(%s)", prop, prop, prop, isUnsigned ? "true" : "");
            break;
          case "bytes":
            gen('if(typeof d%s==="string")', prop)("util.base64.decode(d%s,m%s=util.newBuffer(util.base64.length(d%s)),0)", prop, prop, prop)("else if(d%s.length >= 0)", prop)("m%s=d%s", prop, prop);
            break;
          case "string":
            gen("m%s=String(d%s)", prop, prop);
            break;
          case "bool":
            gen("m%s=Boolean(d%s)", prop, prop);
            break;
        }
      }
      return gen;
    }
    converter.fromObject = function fromObject(mtype) {
      var fields = mtype.fieldsArray;
      var gen = util.codegen(["d"], mtype.name + "$fromObject")("if(d instanceof this.ctor)")("return d");
      if (!fields.length) return gen("return new this.ctor");
      gen("var m=new this.ctor");
      for (var i = 0; i < fields.length; ++i) {
        var field = fields[i].resolve(), prop = util.safeProp(field.name);
        if (field.map) {
          gen("if(d%s){", prop)('if(typeof d%s!=="object")', prop)("throw TypeError(%j)", field.fullName + ": object expected")("m%s={}", prop)("for(var ks=Object.keys(d%s),i=0;i<ks.length;++i){", prop);
          genValuePartial_fromObject(
            gen,
            field,
            /* not sorted */
            i,
            prop + "[ks[i]]"
          )("}")("}");
        } else if (field.repeated) {
          gen("if(d%s){", prop)("if(!Array.isArray(d%s))", prop)("throw TypeError(%j)", field.fullName + ": array expected")("m%s=[]", prop)("for(var i=0;i<d%s.length;++i){", prop);
          genValuePartial_fromObject(
            gen,
            field,
            /* not sorted */
            i,
            prop + "[i]"
          )("}")("}");
        } else {
          if (!(field.resolvedType instanceof Enum)) gen("if(d%s!=null){", prop);
          genValuePartial_fromObject(
            gen,
            field,
            /* not sorted */
            i,
            prop
          );
          if (!(field.resolvedType instanceof Enum)) gen("}");
        }
      }
      return gen("return m");
    };
    function genValuePartial_toObject(gen, field, fieldIndex, prop) {
      if (field.resolvedType) {
        if (field.resolvedType instanceof Enum) gen("d%s=o.enums===String?(types[%i].values[m%s]===undefined?m%s:types[%i].values[m%s]):m%s", prop, fieldIndex, prop, prop, fieldIndex, prop, prop);
        else gen("d%s=types[%i].toObject(m%s,o)", prop, fieldIndex, prop);
      } else {
        var isUnsigned = false;
        switch (field.type) {
          case "double":
          case "float":
            gen("d%s=o.json&&!isFinite(m%s)?String(m%s):m%s", prop, prop, prop, prop);
            break;
          case "uint64":
            isUnsigned = true;
          // eslint-disable-next-line no-fallthrough
          case "int64":
          case "sint64":
          case "fixed64":
          case "sfixed64":
            gen('if(typeof m%s==="number")', prop)("d%s=o.longs===String?String(m%s):m%s", prop, prop, prop)("else")("d%s=o.longs===String?util.Long.prototype.toString.call(m%s):o.longs===Number?new util.LongBits(m%s.low>>>0,m%s.high>>>0).toNumber(%s):m%s", prop, prop, prop, prop, isUnsigned ? "true" : "", prop);
            break;
          case "bytes":
            gen("d%s=o.bytes===String?util.base64.encode(m%s,0,m%s.length):o.bytes===Array?Array.prototype.slice.call(m%s):m%s", prop, prop, prop, prop, prop);
            break;
          default:
            gen("d%s=m%s", prop, prop);
            break;
        }
      }
      return gen;
    }
    converter.toObject = function toObject(mtype) {
      var fields = mtype.fieldsArray.slice().sort(util.compareFieldsById);
      if (!fields.length)
        return util.codegen()("return {}");
      var gen = util.codegen(["m", "o"], mtype.name + "$toObject")("if(!o)")("o={}")("var d={}");
      var repeatedFields = [], mapFields = [], normalFields = [], i = 0;
      for (; i < fields.length; ++i)
        if (!fields[i].partOf)
          (fields[i].resolve().repeated ? repeatedFields : fields[i].map ? mapFields : normalFields).push(fields[i]);
      if (repeatedFields.length) {
        gen("if(o.arrays||o.defaults){");
        for (i = 0; i < repeatedFields.length; ++i) gen("d%s=[]", util.safeProp(repeatedFields[i].name));
        gen("}");
      }
      if (mapFields.length) {
        gen("if(o.objects||o.defaults){");
        for (i = 0; i < mapFields.length; ++i) gen("d%s={}", util.safeProp(mapFields[i].name));
        gen("}");
      }
      if (normalFields.length) {
        gen("if(o.defaults){");
        for (i = 0; i < normalFields.length; ++i) {
          var field = normalFields[i], prop = util.safeProp(field.name);
          if (field.resolvedType instanceof Enum) gen("d%s=o.enums===String?%j:%j", prop, field.resolvedType.valuesById[field.typeDefault], field.typeDefault);
          else if (field.long) gen("if(util.Long){")("var n=new util.Long(%i,%i,%j)", field.typeDefault.low, field.typeDefault.high, field.typeDefault.unsigned)("d%s=o.longs===String?n.toString():o.longs===Number?n.toNumber():n", prop)("}else")("d%s=o.longs===String?%j:%i", prop, field.typeDefault.toString(), field.typeDefault.toNumber());
          else if (field.bytes) {
            var arrayDefault = "[" + Array.prototype.slice.call(field.typeDefault).join(",") + "]";
            gen("if(o.bytes===String)d%s=%j", prop, String.fromCharCode.apply(String, field.typeDefault))("else{")("d%s=%s", prop, arrayDefault)("if(o.bytes!==Array)d%s=util.newBuffer(d%s)", prop, prop)("}");
          } else gen("d%s=%j", prop, field.typeDefault);
        }
        gen("}");
      }
      var hasKs2 = false;
      for (i = 0; i < fields.length; ++i) {
        var field = fields[i], index = mtype._fieldsArray.indexOf(field), prop = util.safeProp(field.name);
        if (field.map) {
          if (!hasKs2) {
            hasKs2 = true;
            gen("var ks2");
          }
          gen("if(m%s&&(ks2=Object.keys(m%s)).length){", prop, prop)("d%s={}", prop)("for(var j=0;j<ks2.length;++j){");
          genValuePartial_toObject(
            gen,
            field,
            /* sorted */
            index,
            prop + "[ks2[j]]"
          )("}");
        } else if (field.repeated) {
          gen("if(m%s&&m%s.length){", prop, prop)("d%s=[]", prop)("for(var j=0;j<m%s.length;++j){", prop);
          genValuePartial_toObject(
            gen,
            field,
            /* sorted */
            index,
            prop + "[j]"
          )("}");
        } else {
          gen("if(m%s!=null&&m.hasOwnProperty(%j)){", prop, field.name);
          genValuePartial_toObject(
            gen,
            field,
            /* sorted */
            index,
            prop
          );
          if (field.partOf) gen("if(o.oneofs)")("d%s=%j", util.safeProp(field.partOf.name), field.name);
        }
        gen("}");
      }
      return gen("return d");
    };
  }
});

// node_modules/protobufjs/src/wrappers.js
var require_wrappers = __commonJS({
  "node_modules/protobufjs/src/wrappers.js"(exports2) {
    "use strict";
    var wrappers = exports2;
    var Message = require_message();
    wrappers[".google.protobuf.Any"] = {
      fromObject: function(object) {
        if (object && object["@type"]) {
          var name = object["@type"].substring(object["@type"].lastIndexOf("/") + 1);
          var type = this.lookup(name);
          if (type) {
            var type_url = object["@type"].charAt(0) === "." ? object["@type"].slice(1) : object["@type"];
            if (type_url.indexOf("/") === -1) {
              type_url = "/" + type_url;
            }
            return this.create({
              type_url,
              value: type.encode(type.fromObject(object)).finish()
            });
          }
        }
        return this.fromObject(object);
      },
      toObject: function(message, options) {
        var googleApi = "type.googleapis.com/";
        var prefix = "";
        var name = "";
        if (options && options.json && message.type_url && message.value) {
          name = message.type_url.substring(message.type_url.lastIndexOf("/") + 1);
          prefix = message.type_url.substring(0, message.type_url.lastIndexOf("/") + 1);
          var type = this.lookup(name);
          if (type)
            message = type.decode(message.value);
        }
        if (!(message instanceof this.ctor) && message instanceof Message) {
          var object = message.$type.toObject(message, options);
          var messageName = message.$type.fullName[0] === "." ? message.$type.fullName.slice(1) : message.$type.fullName;
          if (prefix === "") {
            prefix = googleApi;
          }
          name = prefix + messageName;
          object["@type"] = name;
          return object;
        }
        return this.toObject(message, options);
      }
    };
  }
});

// node_modules/protobufjs/src/type.js
var require_type = __commonJS({
  "node_modules/protobufjs/src/type.js"(exports2, module2) {
    "use strict";
    module2.exports = Type;
    var Namespace = require_namespace();
    ((Type.prototype = Object.create(Namespace.prototype)).constructor = Type).className = "Type";
    var Enum = require_enum();
    var OneOf = require_oneof();
    var Field = require_field();
    var MapField = require_mapfield();
    var Service = require_service2();
    var Message = require_message();
    var Reader = require_reader();
    var Writer = require_writer();
    var util = require_util();
    var encoder = require_encoder();
    var decoder = require_decoder();
    var verifier = require_verifier();
    var converter = require_converter();
    var wrappers = require_wrappers();
    function Type(name, options) {
      Namespace.call(this, name, options);
      this.fields = {};
      this.oneofs = void 0;
      this.extensions = void 0;
      this.reserved = void 0;
      this.group = void 0;
      this._fieldsById = null;
      this._fieldsArray = null;
      this._oneofsArray = null;
      this._ctor = null;
    }
    Object.defineProperties(Type.prototype, {
      /**
       * Message fields by id.
       * @name Type#fieldsById
       * @type {Object.<number,Field>}
       * @readonly
       */
      fieldsById: {
        get: function() {
          if (this._fieldsById)
            return this._fieldsById;
          this._fieldsById = {};
          for (var names = Object.keys(this.fields), i = 0; i < names.length; ++i) {
            var field = this.fields[names[i]], id = field.id;
            if (this._fieldsById[id])
              throw Error("duplicate id " + id + " in " + this);
            this._fieldsById[id] = field;
          }
          return this._fieldsById;
        }
      },
      /**
       * Fields of this message as an array for iteration.
       * @name Type#fieldsArray
       * @type {Field[]}
       * @readonly
       */
      fieldsArray: {
        get: function() {
          return this._fieldsArray || (this._fieldsArray = util.toArray(this.fields));
        }
      },
      /**
       * Oneofs of this message as an array for iteration.
       * @name Type#oneofsArray
       * @type {OneOf[]}
       * @readonly
       */
      oneofsArray: {
        get: function() {
          return this._oneofsArray || (this._oneofsArray = util.toArray(this.oneofs));
        }
      },
      /**
       * The registered constructor, if any registered, otherwise a generic constructor.
       * Assigning a function replaces the internal constructor. If the function does not extend {@link Message} yet, its prototype will be setup accordingly and static methods will be populated. If it already extends {@link Message}, it will just replace the internal constructor.
       * @name Type#ctor
       * @type {Constructor<{}>}
       */
      ctor: {
        get: function() {
          return this._ctor || (this.ctor = Type.generateConstructor(this)());
        },
        set: function(ctor) {
          var prototype = ctor.prototype;
          if (!(prototype instanceof Message)) {
            (ctor.prototype = new Message()).constructor = ctor;
            util.merge(ctor.prototype, prototype);
          }
          ctor.$type = ctor.prototype.$type = this;
          util.merge(ctor, Message, true);
          this._ctor = ctor;
          var i = 0;
          for (; i < /* initializes */
          this.fieldsArray.length; ++i)
            this._fieldsArray[i].resolve();
          var ctorProperties = {};
          for (i = 0; i < /* initializes */
          this.oneofsArray.length; ++i)
            ctorProperties[this._oneofsArray[i].resolve().name] = {
              get: util.oneOfGetter(this._oneofsArray[i].oneof),
              set: util.oneOfSetter(this._oneofsArray[i].oneof)
            };
          if (i)
            Object.defineProperties(ctor.prototype, ctorProperties);
        }
      }
    });
    Type.generateConstructor = function generateConstructor(mtype) {
      var gen = util.codegen(["p"], mtype.name);
      for (var i = 0, field; i < mtype.fieldsArray.length; ++i)
        if ((field = mtype._fieldsArray[i]).map) gen("this%s={}", util.safeProp(field.name));
        else if (field.repeated) gen("this%s=[]", util.safeProp(field.name));
      return gen("if(p)for(var ks=Object.keys(p),i=0;i<ks.length;++i)if(p[ks[i]]!=null)")("this[ks[i]]=p[ks[i]]");
    };
    function clearCache(type) {
      type._fieldsById = type._fieldsArray = type._oneofsArray = null;
      delete type.encode;
      delete type.decode;
      delete type.verify;
      return type;
    }
    Type.fromJSON = function fromJSON(name, json) {
      var type = new Type(name, json.options);
      type.extensions = json.extensions;
      type.reserved = json.reserved;
      var names = Object.keys(json.fields), i = 0;
      for (; i < names.length; ++i)
        type.add(
          (typeof json.fields[names[i]].keyType !== "undefined" ? MapField.fromJSON : Field.fromJSON)(names[i], json.fields[names[i]])
        );
      if (json.oneofs)
        for (names = Object.keys(json.oneofs), i = 0; i < names.length; ++i)
          type.add(OneOf.fromJSON(names[i], json.oneofs[names[i]]));
      if (json.nested)
        for (names = Object.keys(json.nested), i = 0; i < names.length; ++i) {
          var nested = json.nested[names[i]];
          type.add(
            // most to least likely
            (nested.id !== void 0 ? Field.fromJSON : nested.fields !== void 0 ? Type.fromJSON : nested.values !== void 0 ? Enum.fromJSON : nested.methods !== void 0 ? Service.fromJSON : Namespace.fromJSON)(names[i], nested)
          );
        }
      if (json.extensions && json.extensions.length)
        type.extensions = json.extensions;
      if (json.reserved && json.reserved.length)
        type.reserved = json.reserved;
      if (json.group)
        type.group = true;
      if (json.comment)
        type.comment = json.comment;
      if (json.edition)
        type._edition = json.edition;
      type._defaultEdition = "proto3";
      return type;
    };
    Type.prototype.toJSON = function toJSON(toJSONOptions) {
      var inherited = Namespace.prototype.toJSON.call(this, toJSONOptions);
      var keepComments = toJSONOptions ? Boolean(toJSONOptions.keepComments) : false;
      return util.toObject([
        "edition",
        this._editionToJSON(),
        "options",
        inherited && inherited.options || void 0,
        "oneofs",
        Namespace.arrayToJSON(this.oneofsArray, toJSONOptions),
        "fields",
        Namespace.arrayToJSON(this.fieldsArray.filter(function(obj) {
          return !obj.declaringField;
        }), toJSONOptions) || {},
        "extensions",
        this.extensions && this.extensions.length ? this.extensions : void 0,
        "reserved",
        this.reserved && this.reserved.length ? this.reserved : void 0,
        "group",
        this.group || void 0,
        "nested",
        inherited && inherited.nested || void 0,
        "comment",
        keepComments ? this.comment : void 0
      ]);
    };
    Type.prototype.resolveAll = function resolveAll() {
      if (!this._needsRecursiveResolve) return this;
      Namespace.prototype.resolveAll.call(this);
      var oneofs = this.oneofsArray;
      i = 0;
      while (i < oneofs.length)
        oneofs[i++].resolve();
      var fields = this.fieldsArray, i = 0;
      while (i < fields.length)
        fields[i++].resolve();
      return this;
    };
    Type.prototype._resolveFeaturesRecursive = function _resolveFeaturesRecursive(edition) {
      if (!this._needsRecursiveFeatureResolution) return this;
      edition = this._edition || edition;
      Namespace.prototype._resolveFeaturesRecursive.call(this, edition);
      this.oneofsArray.forEach((oneof) => {
        oneof._resolveFeatures(edition);
      });
      this.fieldsArray.forEach((field) => {
        field._resolveFeatures(edition);
      });
      return this;
    };
    Type.prototype.get = function get(name) {
      return this.fields[name] || this.oneofs && this.oneofs[name] || this.nested && this.nested[name] || null;
    };
    Type.prototype.add = function add(object) {
      if (this.get(object.name))
        throw Error("duplicate name '" + object.name + "' in " + this);
      if (object instanceof Field && object.extend === void 0) {
        if (this._fieldsById ? (
          /* istanbul ignore next */
          this._fieldsById[object.id]
        ) : this.fieldsById[object.id])
          throw Error("duplicate id " + object.id + " in " + this);
        if (this.isReservedId(object.id))
          throw Error("id " + object.id + " is reserved in " + this);
        if (this.isReservedName(object.name))
          throw Error("name '" + object.name + "' is reserved in " + this);
        if (object.parent)
          object.parent.remove(object);
        this.fields[object.name] = object;
        object.message = this;
        object.onAdd(this);
        return clearCache(this);
      }
      if (object instanceof OneOf) {
        if (!this.oneofs)
          this.oneofs = {};
        this.oneofs[object.name] = object;
        object.onAdd(this);
        return clearCache(this);
      }
      return Namespace.prototype.add.call(this, object);
    };
    Type.prototype.remove = function remove(object) {
      if (object instanceof Field && object.extend === void 0) {
        if (!this.fields || this.fields[object.name] !== object)
          throw Error(object + " is not a member of " + this);
        delete this.fields[object.name];
        object.parent = null;
        object.onRemove(this);
        return clearCache(this);
      }
      if (object instanceof OneOf) {
        if (!this.oneofs || this.oneofs[object.name] !== object)
          throw Error(object + " is not a member of " + this);
        delete this.oneofs[object.name];
        object.parent = null;
        object.onRemove(this);
        return clearCache(this);
      }
      return Namespace.prototype.remove.call(this, object);
    };
    Type.prototype.isReservedId = function isReservedId(id) {
      return Namespace.isReservedId(this.reserved, id);
    };
    Type.prototype.isReservedName = function isReservedName(name) {
      return Namespace.isReservedName(this.reserved, name);
    };
    Type.prototype.create = function create(properties) {
      return new this.ctor(properties);
    };
    Type.prototype.setup = function setup() {
      var fullName = this.fullName, types = [];
      for (var i = 0; i < /* initializes */
      this.fieldsArray.length; ++i)
        types.push(this._fieldsArray[i].resolve().resolvedType);
      this.encode = encoder(this)({
        Writer,
        types,
        util
      });
      this.decode = decoder(this)({
        Reader,
        types,
        util
      });
      this.verify = verifier(this)({
        types,
        util
      });
      this.fromObject = converter.fromObject(this)({
        types,
        util
      });
      this.toObject = converter.toObject(this)({
        types,
        util
      });
      var wrapper = wrappers[fullName];
      if (wrapper) {
        var originalThis = Object.create(this);
        originalThis.fromObject = this.fromObject;
        this.fromObject = wrapper.fromObject.bind(originalThis);
        originalThis.toObject = this.toObject;
        this.toObject = wrapper.toObject.bind(originalThis);
      }
      return this;
    };
    Type.prototype.encode = function encode_setup(message, writer) {
      return this.setup().encode(message, writer);
    };
    Type.prototype.encodeDelimited = function encodeDelimited(message, writer) {
      return this.encode(message, writer && writer.len ? writer.fork() : writer).ldelim();
    };
    Type.prototype.decode = function decode_setup(reader, length) {
      return this.setup().decode(reader, length);
    };
    Type.prototype.decodeDelimited = function decodeDelimited(reader) {
      if (!(reader instanceof Reader))
        reader = Reader.create(reader);
      return this.decode(reader, reader.uint32());
    };
    Type.prototype.verify = function verify_setup(message) {
      return this.setup().verify(message);
    };
    Type.prototype.fromObject = function fromObject(object) {
      return this.setup().fromObject(object);
    };
    Type.prototype.toObject = function toObject(message, options) {
      return this.setup().toObject(message, options);
    };
    Type.d = function decorateType(typeName) {
      return function typeDecorator(target) {
        util.decorateType(target, typeName);
      };
    };
  }
});

// node_modules/protobufjs/src/root.js
var require_root = __commonJS({
  "node_modules/protobufjs/src/root.js"(exports2, module2) {
    "use strict";
    module2.exports = Root;
    var Namespace = require_namespace();
    ((Root.prototype = Object.create(Namespace.prototype)).constructor = Root).className = "Root";
    var Field = require_field();
    var Enum = require_enum();
    var OneOf = require_oneof();
    var util = require_util();
    var Type;
    var parse;
    var common;
    function Root(options) {
      Namespace.call(this, "", options);
      this.deferred = [];
      this.files = [];
      this._edition = "proto2";
      this._fullyQualifiedObjects = {};
    }
    Root.fromJSON = function fromJSON(json, root) {
      if (!root)
        root = new Root();
      if (json.options)
        root.setOptions(json.options);
      return root.addJSON(json.nested).resolveAll();
    };
    Root.prototype.resolvePath = util.path.resolve;
    Root.prototype.fetch = util.fetch;
    function SYNC() {
    }
    Root.prototype.load = function load(filename, options, callback) {
      if (typeof options === "function") {
        callback = options;
        options = void 0;
      }
      var self2 = this;
      if (!callback) {
        return util.asPromise(load, self2, filename, options);
      }
      var sync = callback === SYNC;
      function finish(err, root) {
        if (!callback) {
          return;
        }
        if (sync) {
          throw err;
        }
        if (root) {
          root.resolveAll();
        }
        var cb = callback;
        callback = null;
        cb(err, root);
      }
      function getBundledFileName(filename2) {
        var idx = filename2.lastIndexOf("google/protobuf/");
        if (idx > -1) {
          var altname = filename2.substring(idx);
          if (altname in common) return altname;
        }
        return null;
      }
      function process2(filename2, source) {
        try {
          if (util.isString(source) && source.charAt(0) === "{")
            source = JSON.parse(source);
          if (!util.isString(source))
            self2.setOptions(source.options).addJSON(source.nested);
          else {
            parse.filename = filename2;
            var parsed = parse(source, self2, options), resolved2, i2 = 0;
            if (parsed.imports) {
              for (; i2 < parsed.imports.length; ++i2)
                if (resolved2 = getBundledFileName(parsed.imports[i2]) || self2.resolvePath(filename2, parsed.imports[i2]))
                  fetch(resolved2);
            }
            if (parsed.weakImports) {
              for (i2 = 0; i2 < parsed.weakImports.length; ++i2)
                if (resolved2 = getBundledFileName(parsed.weakImports[i2]) || self2.resolvePath(filename2, parsed.weakImports[i2]))
                  fetch(resolved2, true);
            }
          }
        } catch (err) {
          finish(err);
        }
        if (!sync && !queued) {
          finish(null, self2);
        }
      }
      function fetch(filename2, weak) {
        filename2 = getBundledFileName(filename2) || filename2;
        if (self2.files.indexOf(filename2) > -1) {
          return;
        }
        self2.files.push(filename2);
        if (filename2 in common) {
          if (sync) {
            process2(filename2, common[filename2]);
          } else {
            ++queued;
            setTimeout(function() {
              --queued;
              process2(filename2, common[filename2]);
            });
          }
          return;
        }
        if (sync) {
          var source;
          try {
            source = util.fs.readFileSync(filename2).toString("utf8");
          } catch (err) {
            if (!weak)
              finish(err);
            return;
          }
          process2(filename2, source);
        } else {
          ++queued;
          self2.fetch(filename2, function(err, source2) {
            --queued;
            if (!callback) {
              return;
            }
            if (err) {
              if (!weak)
                finish(err);
              else if (!queued)
                finish(null, self2);
              return;
            }
            process2(filename2, source2);
          });
        }
      }
      var queued = 0;
      if (util.isString(filename)) {
        filename = [filename];
      }
      for (var i = 0, resolved; i < filename.length; ++i)
        if (resolved = self2.resolvePath("", filename[i]))
          fetch(resolved);
      if (sync) {
        self2.resolveAll();
        return self2;
      }
      if (!queued) {
        finish(null, self2);
      }
      return self2;
    };
    Root.prototype.loadSync = function loadSync(filename, options) {
      if (!util.isNode)
        throw Error("not supported");
      return this.load(filename, options, SYNC);
    };
    Root.prototype.resolveAll = function resolveAll() {
      if (!this._needsRecursiveResolve) return this;
      if (this.deferred.length)
        throw Error("unresolvable extensions: " + this.deferred.map(function(field) {
          return "'extend " + field.extend + "' in " + field.parent.fullName;
        }).join(", "));
      return Namespace.prototype.resolveAll.call(this);
    };
    var exposeRe = /^[A-Z]/;
    function tryHandleExtension(root, field) {
      var extendedType = field.parent.lookup(field.extend);
      if (extendedType) {
        var sisterField = new Field(field.fullName, field.id, field.type, field.rule, void 0, field.options);
        if (extendedType.get(sisterField.name)) {
          return true;
        }
        sisterField.declaringField = field;
        field.extensionField = sisterField;
        extendedType.add(sisterField);
        return true;
      }
      return false;
    }
    Root.prototype._handleAdd = function _handleAdd(object) {
      if (object instanceof Field) {
        if (
          /* an extension field (implies not part of a oneof) */
          object.extend !== void 0 && /* not already handled */
          !object.extensionField
        ) {
          if (!tryHandleExtension(this, object))
            this.deferred.push(object);
        }
      } else if (object instanceof Enum) {
        if (exposeRe.test(object.name))
          object.parent[object.name] = object.values;
      } else if (!(object instanceof OneOf)) {
        if (object instanceof Type)
          for (var i = 0; i < this.deferred.length; )
            if (tryHandleExtension(this, this.deferred[i]))
              this.deferred.splice(i, 1);
            else
              ++i;
        for (var j = 0; j < /* initializes */
        object.nestedArray.length; ++j)
          this._handleAdd(object._nestedArray[j]);
        if (exposeRe.test(object.name))
          object.parent[object.name] = object;
      }
      if (object instanceof Type || object instanceof Enum || object instanceof Field) {
        this._fullyQualifiedObjects[object.fullName] = object;
      }
    };
    Root.prototype._handleRemove = function _handleRemove(object) {
      if (object instanceof Field) {
        if (
          /* an extension field */
          object.extend !== void 0
        ) {
          if (
            /* already handled */
            object.extensionField
          ) {
            object.extensionField.parent.remove(object.extensionField);
            object.extensionField = null;
          } else {
            var index = this.deferred.indexOf(object);
            if (index > -1)
              this.deferred.splice(index, 1);
          }
        }
      } else if (object instanceof Enum) {
        if (exposeRe.test(object.name))
          delete object.parent[object.name];
      } else if (object instanceof Namespace) {
        for (var i = 0; i < /* initializes */
        object.nestedArray.length; ++i)
          this._handleRemove(object._nestedArray[i]);
        if (exposeRe.test(object.name))
          delete object.parent[object.name];
      }
      delete this._fullyQualifiedObjects[object.fullName];
    };
    Root._configure = function(Type_, parse_, common_) {
      Type = Type_;
      parse = parse_;
      common = common_;
    };
  }
});

// node_modules/protobufjs/src/util.js
var require_util = __commonJS({
  "node_modules/protobufjs/src/util.js"(exports2, module2) {
    "use strict";
    var util = module2.exports = require_minimal();
    var roots = require_roots();
    var Type;
    var Enum;
    util.codegen = require_codegen();
    util.fetch = require_fetch();
    util.path = require_path();
    util.fs = util.inquire("fs");
    util.toArray = function toArray(object) {
      if (object) {
        var keys = Object.keys(object), array = new Array(keys.length), index = 0;
        while (index < keys.length)
          array[index] = object[keys[index++]];
        return array;
      }
      return [];
    };
    util.toObject = function toObject(array) {
      var object = {}, index = 0;
      while (index < array.length) {
        var key = array[index++], val = array[index++];
        if (val !== void 0)
          object[key] = val;
      }
      return object;
    };
    var safePropBackslashRe = /\\/g;
    var safePropQuoteRe = /"/g;
    util.isReserved = function isReserved(name) {
      return /^(?:do|if|in|for|let|new|try|var|case|else|enum|eval|false|null|this|true|void|with|break|catch|class|const|super|throw|while|yield|delete|export|import|public|return|static|switch|typeof|default|extends|finally|package|private|continue|debugger|function|arguments|interface|protected|implements|instanceof)$/.test(name);
    };
    util.safeProp = function safeProp(prop) {
      if (!/^[$\w_]+$/.test(prop) || util.isReserved(prop))
        return '["' + prop.replace(safePropBackslashRe, "\\\\").replace(safePropQuoteRe, '\\"') + '"]';
      return "." + prop;
    };
    util.ucFirst = function ucFirst(str) {
      return str.charAt(0).toUpperCase() + str.substring(1);
    };
    var camelCaseRe = /_([a-z])/g;
    util.camelCase = function camelCase(str) {
      return str.substring(0, 1) + str.substring(1).replace(camelCaseRe, function($0, $1) {
        return $1.toUpperCase();
      });
    };
    util.compareFieldsById = function compareFieldsById(a, b) {
      return a.id - b.id;
    };
    util.decorateType = function decorateType(ctor, typeName) {
      if (ctor.$type) {
        if (typeName && ctor.$type.name !== typeName) {
          util.decorateRoot.remove(ctor.$type);
          ctor.$type.name = typeName;
          util.decorateRoot.add(ctor.$type);
        }
        return ctor.$type;
      }
      if (!Type)
        Type = require_type();
      var type = new Type(typeName || ctor.name);
      util.decorateRoot.add(type);
      type.ctor = ctor;
      Object.defineProperty(ctor, "$type", { value: type, enumerable: false });
      Object.defineProperty(ctor.prototype, "$type", { value: type, enumerable: false });
      return type;
    };
    var decorateEnumIndex = 0;
    util.decorateEnum = function decorateEnum(object) {
      if (object.$type)
        return object.$type;
      if (!Enum)
        Enum = require_enum();
      var enm = new Enum("Enum" + decorateEnumIndex++, object);
      util.decorateRoot.add(enm);
      Object.defineProperty(object, "$type", { value: enm, enumerable: false });
      return enm;
    };
    util.setProperty = function setProperty(dst, path2, value, ifNotSet) {
      function setProp(dst2, path3, value2) {
        var part = path3.shift();
        if (part === "__proto__" || part === "prototype") {
          return dst2;
        }
        if (path3.length > 0) {
          dst2[part] = setProp(dst2[part] || {}, path3, value2);
        } else {
          var prevValue = dst2[part];
          if (prevValue && ifNotSet)
            return dst2;
          if (prevValue)
            value2 = [].concat(prevValue).concat(value2);
          dst2[part] = value2;
        }
        return dst2;
      }
      if (typeof dst !== "object")
        throw TypeError("dst must be an object");
      if (!path2)
        throw TypeError("path must be specified");
      path2 = path2.split(".");
      return setProp(dst, path2, value);
    };
    Object.defineProperty(util, "decorateRoot", {
      get: function() {
        return roots["decorated"] || (roots["decorated"] = new (require_root())());
      }
    });
  }
});

// node_modules/protobufjs/src/types.js
var require_types = __commonJS({
  "node_modules/protobufjs/src/types.js"(exports2) {
    "use strict";
    var types = exports2;
    var util = require_util();
    var s = [
      "double",
      // 0
      "float",
      // 1
      "int32",
      // 2
      "uint32",
      // 3
      "sint32",
      // 4
      "fixed32",
      // 5
      "sfixed32",
      // 6
      "int64",
      // 7
      "uint64",
      // 8
      "sint64",
      // 9
      "fixed64",
      // 10
      "sfixed64",
      // 11
      "bool",
      // 12
      "string",
      // 13
      "bytes"
      // 14
    ];
    function bake(values, offset) {
      var i = 0, o = {};
      offset |= 0;
      while (i < values.length) o[s[i + offset]] = values[i++];
      return o;
    }
    types.basic = bake([
      /* double   */
      1,
      /* float    */
      5,
      /* int32    */
      0,
      /* uint32   */
      0,
      /* sint32   */
      0,
      /* fixed32  */
      5,
      /* sfixed32 */
      5,
      /* int64    */
      0,
      /* uint64   */
      0,
      /* sint64   */
      0,
      /* fixed64  */
      1,
      /* sfixed64 */
      1,
      /* bool     */
      0,
      /* string   */
      2,
      /* bytes    */
      2
    ]);
    types.defaults = bake([
      /* double   */
      0,
      /* float    */
      0,
      /* int32    */
      0,
      /* uint32   */
      0,
      /* sint32   */
      0,
      /* fixed32  */
      0,
      /* sfixed32 */
      0,
      /* int64    */
      0,
      /* uint64   */
      0,
      /* sint64   */
      0,
      /* fixed64  */
      0,
      /* sfixed64 */
      0,
      /* bool     */
      false,
      /* string   */
      "",
      /* bytes    */
      util.emptyArray,
      /* message  */
      null
    ]);
    types.long = bake([
      /* int64    */
      0,
      /* uint64   */
      0,
      /* sint64   */
      0,
      /* fixed64  */
      1,
      /* sfixed64 */
      1
    ], 7);
    types.mapKey = bake([
      /* int32    */
      0,
      /* uint32   */
      0,
      /* sint32   */
      0,
      /* fixed32  */
      5,
      /* sfixed32 */
      5,
      /* int64    */
      0,
      /* uint64   */
      0,
      /* sint64   */
      0,
      /* fixed64  */
      1,
      /* sfixed64 */
      1,
      /* bool     */
      0,
      /* string   */
      2
    ], 2);
    types.packed = bake([
      /* double   */
      1,
      /* float    */
      5,
      /* int32    */
      0,
      /* uint32   */
      0,
      /* sint32   */
      0,
      /* fixed32  */
      5,
      /* sfixed32 */
      5,
      /* int64    */
      0,
      /* uint64   */
      0,
      /* sint64   */
      0,
      /* fixed64  */
      1,
      /* sfixed64 */
      1,
      /* bool     */
      0
    ]);
  }
});

// node_modules/protobufjs/src/field.js
var require_field = __commonJS({
  "node_modules/protobufjs/src/field.js"(exports2, module2) {
    "use strict";
    module2.exports = Field;
    var ReflectionObject = require_object();
    ((Field.prototype = Object.create(ReflectionObject.prototype)).constructor = Field).className = "Field";
    var Enum = require_enum();
    var types = require_types();
    var util = require_util();
    var Type;
    var ruleRe = /^required|optional|repeated$/;
    Field.fromJSON = function fromJSON(name, json) {
      var field = new Field(name, json.id, json.type, json.rule, json.extend, json.options, json.comment);
      if (json.edition)
        field._edition = json.edition;
      field._defaultEdition = "proto3";
      return field;
    };
    function Field(name, id, type, rule, extend, options, comment) {
      if (util.isObject(rule)) {
        comment = extend;
        options = rule;
        rule = extend = void 0;
      } else if (util.isObject(extend)) {
        comment = options;
        options = extend;
        extend = void 0;
      }
      ReflectionObject.call(this, name, options);
      if (!util.isInteger(id) || id < 0)
        throw TypeError("id must be a non-negative integer");
      if (!util.isString(type))
        throw TypeError("type must be a string");
      if (rule !== void 0 && !ruleRe.test(rule = rule.toString().toLowerCase()))
        throw TypeError("rule must be a string rule");
      if (extend !== void 0 && !util.isString(extend))
        throw TypeError("extend must be a string");
      if (rule === "proto3_optional") {
        rule = "optional";
      }
      this.rule = rule && rule !== "optional" ? rule : void 0;
      this.type = type;
      this.id = id;
      this.extend = extend || void 0;
      this.repeated = rule === "repeated";
      this.map = false;
      this.message = null;
      this.partOf = null;
      this.typeDefault = null;
      this.defaultValue = null;
      this.long = util.Long ? types.long[type] !== void 0 : (
        /* istanbul ignore next */
        false
      );
      this.bytes = type === "bytes";
      this.resolvedType = null;
      this.extensionField = null;
      this.declaringField = null;
      this.comment = comment;
    }
    Object.defineProperty(Field.prototype, "required", {
      get: function() {
        return this._features.field_presence === "LEGACY_REQUIRED";
      }
    });
    Object.defineProperty(Field.prototype, "optional", {
      get: function() {
        return !this.required;
      }
    });
    Object.defineProperty(Field.prototype, "delimited", {
      get: function() {
        return this.resolvedType instanceof Type && this._features.message_encoding === "DELIMITED";
      }
    });
    Object.defineProperty(Field.prototype, "packed", {
      get: function() {
        return this._features.repeated_field_encoding === "PACKED";
      }
    });
    Object.defineProperty(Field.prototype, "hasPresence", {
      get: function() {
        if (this.repeated || this.map) {
          return false;
        }
        return this.partOf || // oneofs
        this.declaringField || this.extensionField || // extensions
        this._features.field_presence !== "IMPLICIT";
      }
    });
    Field.prototype.setOption = function setOption(name, value, ifNotSet) {
      return ReflectionObject.prototype.setOption.call(this, name, value, ifNotSet);
    };
    Field.prototype.toJSON = function toJSON(toJSONOptions) {
      var keepComments = toJSONOptions ? Boolean(toJSONOptions.keepComments) : false;
      return util.toObject([
        "edition",
        this._editionToJSON(),
        "rule",
        this.rule !== "optional" && this.rule || void 0,
        "type",
        this.type,
        "id",
        this.id,
        "extend",
        this.extend,
        "options",
        this.options,
        "comment",
        keepComments ? this.comment : void 0
      ]);
    };
    Field.prototype.resolve = function resolve() {
      if (this.resolved)
        return this;
      if ((this.typeDefault = types.defaults[this.type]) === void 0) {
        this.resolvedType = (this.declaringField ? this.declaringField.parent : this.parent).lookupTypeOrEnum(this.type);
        if (this.resolvedType instanceof Type)
          this.typeDefault = null;
        else
          this.typeDefault = this.resolvedType.values[Object.keys(this.resolvedType.values)[0]];
      } else if (this.options && this.options.proto3_optional) {
        this.typeDefault = null;
      }
      if (this.options && this.options["default"] != null) {
        this.typeDefault = this.options["default"];
        if (this.resolvedType instanceof Enum && typeof this.typeDefault === "string")
          this.typeDefault = this.resolvedType.values[this.typeDefault];
      }
      if (this.options) {
        if (this.options.packed !== void 0 && this.resolvedType && !(this.resolvedType instanceof Enum))
          delete this.options.packed;
        if (!Object.keys(this.options).length)
          this.options = void 0;
      }
      if (this.long) {
        this.typeDefault = util.Long.fromNumber(this.typeDefault, this.type.charAt(0) === "u");
        if (Object.freeze)
          Object.freeze(this.typeDefault);
      } else if (this.bytes && typeof this.typeDefault === "string") {
        var buf;
        if (util.base64.test(this.typeDefault))
          util.base64.decode(this.typeDefault, buf = util.newBuffer(util.base64.length(this.typeDefault)), 0);
        else
          util.utf8.write(this.typeDefault, buf = util.newBuffer(util.utf8.length(this.typeDefault)), 0);
        this.typeDefault = buf;
      }
      if (this.map)
        this.defaultValue = util.emptyObject;
      else if (this.repeated)
        this.defaultValue = util.emptyArray;
      else
        this.defaultValue = this.typeDefault;
      if (this.parent instanceof Type)
        this.parent.ctor.prototype[this.name] = this.defaultValue;
      return ReflectionObject.prototype.resolve.call(this);
    };
    Field.prototype._inferLegacyProtoFeatures = function _inferLegacyProtoFeatures(edition) {
      if (edition !== "proto2" && edition !== "proto3") {
        return {};
      }
      var features = {};
      if (this.rule === "required") {
        features.field_presence = "LEGACY_REQUIRED";
      }
      if (this.parent && types.defaults[this.type] === void 0) {
        var type = this.parent.get(this.type.split(".").pop());
        if (type && type instanceof Type && type.group) {
          features.message_encoding = "DELIMITED";
        }
      }
      if (this.getOption("packed") === true) {
        features.repeated_field_encoding = "PACKED";
      } else if (this.getOption("packed") === false) {
        features.repeated_field_encoding = "EXPANDED";
      }
      return features;
    };
    Field.prototype._resolveFeatures = function _resolveFeatures(edition) {
      return ReflectionObject.prototype._resolveFeatures.call(this, this._edition || edition);
    };
    Field.d = function decorateField(fieldId, fieldType, fieldRule, defaultValue) {
      if (typeof fieldType === "function")
        fieldType = util.decorateType(fieldType).name;
      else if (fieldType && typeof fieldType === "object")
        fieldType = util.decorateEnum(fieldType).name;
      return function fieldDecorator(prototype, fieldName) {
        util.decorateType(prototype.constructor).add(new Field(fieldName, fieldId, fieldType, fieldRule, { "default": defaultValue }));
      };
    };
    Field._configure = function configure(Type_) {
      Type = Type_;
    };
  }
});

// node_modules/protobufjs/src/oneof.js
var require_oneof = __commonJS({
  "node_modules/protobufjs/src/oneof.js"(exports2, module2) {
    "use strict";
    module2.exports = OneOf;
    var ReflectionObject = require_object();
    ((OneOf.prototype = Object.create(ReflectionObject.prototype)).constructor = OneOf).className = "OneOf";
    var Field = require_field();
    var util = require_util();
    function OneOf(name, fieldNames, options, comment) {
      if (!Array.isArray(fieldNames)) {
        options = fieldNames;
        fieldNames = void 0;
      }
      ReflectionObject.call(this, name, options);
      if (!(fieldNames === void 0 || Array.isArray(fieldNames)))
        throw TypeError("fieldNames must be an Array");
      this.oneof = fieldNames || [];
      this.fieldsArray = [];
      this.comment = comment;
    }
    OneOf.fromJSON = function fromJSON(name, json) {
      return new OneOf(name, json.oneof, json.options, json.comment);
    };
    OneOf.prototype.toJSON = function toJSON(toJSONOptions) {
      var keepComments = toJSONOptions ? Boolean(toJSONOptions.keepComments) : false;
      return util.toObject([
        "options",
        this.options,
        "oneof",
        this.oneof,
        "comment",
        keepComments ? this.comment : void 0
      ]);
    };
    function addFieldsToParent(oneof) {
      if (oneof.parent) {
        for (var i = 0; i < oneof.fieldsArray.length; ++i)
          if (!oneof.fieldsArray[i].parent)
            oneof.parent.add(oneof.fieldsArray[i]);
      }
    }
    OneOf.prototype.add = function add(field) {
      if (!(field instanceof Field))
        throw TypeError("field must be a Field");
      if (field.parent && field.parent !== this.parent)
        field.parent.remove(field);
      this.oneof.push(field.name);
      this.fieldsArray.push(field);
      field.partOf = this;
      addFieldsToParent(this);
      return this;
    };
    OneOf.prototype.remove = function remove(field) {
      if (!(field instanceof Field))
        throw TypeError("field must be a Field");
      var index = this.fieldsArray.indexOf(field);
      if (index < 0)
        throw Error(field + " is not a member of " + this);
      this.fieldsArray.splice(index, 1);
      index = this.oneof.indexOf(field.name);
      if (index > -1)
        this.oneof.splice(index, 1);
      field.partOf = null;
      return this;
    };
    OneOf.prototype.onAdd = function onAdd(parent) {
      ReflectionObject.prototype.onAdd.call(this, parent);
      var self2 = this;
      for (var i = 0; i < this.oneof.length; ++i) {
        var field = parent.get(this.oneof[i]);
        if (field && !field.partOf) {
          field.partOf = self2;
          self2.fieldsArray.push(field);
        }
      }
      addFieldsToParent(this);
    };
    OneOf.prototype.onRemove = function onRemove(parent) {
      for (var i = 0, field; i < this.fieldsArray.length; ++i)
        if ((field = this.fieldsArray[i]).parent)
          field.parent.remove(field);
      ReflectionObject.prototype.onRemove.call(this, parent);
    };
    Object.defineProperty(OneOf.prototype, "isProto3Optional", {
      get: function() {
        if (this.fieldsArray == null || this.fieldsArray.length !== 1) {
          return false;
        }
        var field = this.fieldsArray[0];
        return field.options != null && field.options["proto3_optional"] === true;
      }
    });
    OneOf.d = function decorateOneOf() {
      var fieldNames = new Array(arguments.length), index = 0;
      while (index < arguments.length)
        fieldNames[index] = arguments[index++];
      return function oneOfDecorator(prototype, oneofName) {
        util.decorateType(prototype.constructor).add(new OneOf(oneofName, fieldNames));
        Object.defineProperty(prototype, oneofName, {
          get: util.oneOfGetter(fieldNames),
          set: util.oneOfSetter(fieldNames)
        });
      };
    };
  }
});

// node_modules/protobufjs/src/object.js
var require_object = __commonJS({
  "node_modules/protobufjs/src/object.js"(exports2, module2) {
    "use strict";
    module2.exports = ReflectionObject;
    ReflectionObject.className = "ReflectionObject";
    var OneOf = require_oneof();
    var util = require_util();
    var Root;
    var editions2023Defaults = { enum_type: "OPEN", field_presence: "EXPLICIT", json_format: "ALLOW", message_encoding: "LENGTH_PREFIXED", repeated_field_encoding: "PACKED", utf8_validation: "VERIFY" };
    var proto2Defaults = { enum_type: "CLOSED", field_presence: "EXPLICIT", json_format: "LEGACY_BEST_EFFORT", message_encoding: "LENGTH_PREFIXED", repeated_field_encoding: "EXPANDED", utf8_validation: "NONE" };
    var proto3Defaults = { enum_type: "OPEN", field_presence: "IMPLICIT", json_format: "ALLOW", message_encoding: "LENGTH_PREFIXED", repeated_field_encoding: "PACKED", utf8_validation: "VERIFY" };
    function ReflectionObject(name, options) {
      if (!util.isString(name))
        throw TypeError("name must be a string");
      if (options && !util.isObject(options))
        throw TypeError("options must be an object");
      this.options = options;
      this.parsedOptions = null;
      this.name = name;
      this._edition = null;
      this._defaultEdition = "proto2";
      this._features = {};
      this._featuresResolved = false;
      this.parent = null;
      this.resolved = false;
      this.comment = null;
      this.filename = null;
    }
    Object.defineProperties(ReflectionObject.prototype, {
      /**
       * Reference to the root namespace.
       * @name ReflectionObject#root
       * @type {Root}
       * @readonly
       */
      root: {
        get: function() {
          var ptr = this;
          while (ptr.parent !== null)
            ptr = ptr.parent;
          return ptr;
        }
      },
      /**
       * Full name including leading dot.
       * @name ReflectionObject#fullName
       * @type {string}
       * @readonly
       */
      fullName: {
        get: function() {
          var path2 = [this.name], ptr = this.parent;
          while (ptr) {
            path2.unshift(ptr.name);
            ptr = ptr.parent;
          }
          return path2.join(".");
        }
      }
    });
    ReflectionObject.prototype.toJSON = /* istanbul ignore next */
    function toJSON() {
      throw Error();
    };
    ReflectionObject.prototype.onAdd = function onAdd(parent) {
      if (this.parent && this.parent !== parent)
        this.parent.remove(this);
      this.parent = parent;
      this.resolved = false;
      var root = parent.root;
      if (root instanceof Root)
        root._handleAdd(this);
    };
    ReflectionObject.prototype.onRemove = function onRemove(parent) {
      var root = parent.root;
      if (root instanceof Root)
        root._handleRemove(this);
      this.parent = null;
      this.resolved = false;
    };
    ReflectionObject.prototype.resolve = function resolve() {
      if (this.resolved)
        return this;
      if (this.root instanceof Root)
        this.resolved = true;
      return this;
    };
    ReflectionObject.prototype._resolveFeaturesRecursive = function _resolveFeaturesRecursive(edition) {
      return this._resolveFeatures(this._edition || edition);
    };
    ReflectionObject.prototype._resolveFeatures = function _resolveFeatures(edition) {
      if (this._featuresResolved) {
        return;
      }
      var defaults = {};
      if (!edition) {
        throw new Error("Unknown edition for " + this.fullName);
      }
      var protoFeatures = Object.assign(
        this.options ? Object.assign({}, this.options.features) : {},
        this._inferLegacyProtoFeatures(edition)
      );
      if (this._edition) {
        if (edition === "proto2") {
          defaults = Object.assign({}, proto2Defaults);
        } else if (edition === "proto3") {
          defaults = Object.assign({}, proto3Defaults);
        } else if (edition === "2023") {
          defaults = Object.assign({}, editions2023Defaults);
        } else {
          throw new Error("Unknown edition: " + edition);
        }
        this._features = Object.assign(defaults, protoFeatures || {});
        this._featuresResolved = true;
        return;
      }
      if (this.partOf instanceof OneOf) {
        var lexicalParentFeaturesCopy = Object.assign({}, this.partOf._features);
        this._features = Object.assign(lexicalParentFeaturesCopy, protoFeatures || {});
      } else if (this.declaringField) {
      } else if (this.parent) {
        var parentFeaturesCopy = Object.assign({}, this.parent._features);
        this._features = Object.assign(parentFeaturesCopy, protoFeatures || {});
      } else {
        throw new Error("Unable to find a parent for " + this.fullName);
      }
      if (this.extensionField) {
        this.extensionField._features = this._features;
      }
      this._featuresResolved = true;
    };
    ReflectionObject.prototype._inferLegacyProtoFeatures = function _inferLegacyProtoFeatures() {
      return {};
    };
    ReflectionObject.prototype.getOption = function getOption(name) {
      if (this.options)
        return this.options[name];
      return void 0;
    };
    ReflectionObject.prototype.setOption = function setOption(name, value, ifNotSet) {
      if (!this.options)
        this.options = {};
      if (/^features\./.test(name)) {
        util.setProperty(this.options, name, value, ifNotSet);
      } else if (!ifNotSet || this.options[name] === void 0) {
        if (this.getOption(name) !== value) this.resolved = false;
        this.options[name] = value;
      }
      return this;
    };
    ReflectionObject.prototype.setParsedOption = function setParsedOption(name, value, propName) {
      if (!this.parsedOptions) {
        this.parsedOptions = [];
      }
      var parsedOptions = this.parsedOptions;
      if (propName) {
        var opt = parsedOptions.find(function(opt2) {
          return Object.prototype.hasOwnProperty.call(opt2, name);
        });
        if (opt) {
          var newValue = opt[name];
          util.setProperty(newValue, propName, value);
        } else {
          opt = {};
          opt[name] = util.setProperty({}, propName, value);
          parsedOptions.push(opt);
        }
      } else {
        var newOpt = {};
        newOpt[name] = value;
        parsedOptions.push(newOpt);
      }
      return this;
    };
    ReflectionObject.prototype.setOptions = function setOptions(options, ifNotSet) {
      if (options)
        for (var keys = Object.keys(options), i = 0; i < keys.length; ++i)
          this.setOption(keys[i], options[keys[i]], ifNotSet);
      return this;
    };
    ReflectionObject.prototype.toString = function toString() {
      var className = this.constructor.className, fullName = this.fullName;
      if (fullName.length)
        return className + " " + fullName;
      return className;
    };
    ReflectionObject.prototype._editionToJSON = function _editionToJSON() {
      if (!this._edition || this._edition === "proto3") {
        return void 0;
      }
      return this._edition;
    };
    ReflectionObject._configure = function(Root_) {
      Root = Root_;
    };
  }
});

// node_modules/protobufjs/src/enum.js
var require_enum = __commonJS({
  "node_modules/protobufjs/src/enum.js"(exports2, module2) {
    "use strict";
    module2.exports = Enum;
    var ReflectionObject = require_object();
    ((Enum.prototype = Object.create(ReflectionObject.prototype)).constructor = Enum).className = "Enum";
    var Namespace = require_namespace();
    var util = require_util();
    function Enum(name, values, options, comment, comments, valuesOptions) {
      ReflectionObject.call(this, name, options);
      if (values && typeof values !== "object")
        throw TypeError("values must be an object");
      this.valuesById = {};
      this.values = Object.create(this.valuesById);
      this.comment = comment;
      this.comments = comments || {};
      this.valuesOptions = valuesOptions;
      this._valuesFeatures = {};
      this.reserved = void 0;
      if (values) {
        for (var keys = Object.keys(values), i = 0; i < keys.length; ++i)
          if (typeof values[keys[i]] === "number")
            this.valuesById[this.values[keys[i]] = values[keys[i]]] = keys[i];
      }
    }
    Enum.prototype._resolveFeatures = function _resolveFeatures(edition) {
      edition = this._edition || edition;
      ReflectionObject.prototype._resolveFeatures.call(this, edition);
      Object.keys(this.values).forEach((key) => {
        var parentFeaturesCopy = Object.assign({}, this._features);
        this._valuesFeatures[key] = Object.assign(parentFeaturesCopy, this.valuesOptions && this.valuesOptions[key] && this.valuesOptions[key].features);
      });
      return this;
    };
    Enum.fromJSON = function fromJSON(name, json) {
      var enm = new Enum(name, json.values, json.options, json.comment, json.comments);
      enm.reserved = json.reserved;
      if (json.edition)
        enm._edition = json.edition;
      enm._defaultEdition = "proto3";
      return enm;
    };
    Enum.prototype.toJSON = function toJSON(toJSONOptions) {
      var keepComments = toJSONOptions ? Boolean(toJSONOptions.keepComments) : false;
      return util.toObject([
        "edition",
        this._editionToJSON(),
        "options",
        this.options,
        "valuesOptions",
        this.valuesOptions,
        "values",
        this.values,
        "reserved",
        this.reserved && this.reserved.length ? this.reserved : void 0,
        "comment",
        keepComments ? this.comment : void 0,
        "comments",
        keepComments ? this.comments : void 0
      ]);
    };
    Enum.prototype.add = function add(name, id, comment, options) {
      if (!util.isString(name))
        throw TypeError("name must be a string");
      if (!util.isInteger(id))
        throw TypeError("id must be an integer");
      if (this.values[name] !== void 0)
        throw Error("duplicate name '" + name + "' in " + this);
      if (this.isReservedId(id))
        throw Error("id " + id + " is reserved in " + this);
      if (this.isReservedName(name))
        throw Error("name '" + name + "' is reserved in " + this);
      if (this.valuesById[id] !== void 0) {
        if (!(this.options && this.options.allow_alias))
          throw Error("duplicate id " + id + " in " + this);
        this.values[name] = id;
      } else
        this.valuesById[this.values[name] = id] = name;
      if (options) {
        if (this.valuesOptions === void 0)
          this.valuesOptions = {};
        this.valuesOptions[name] = options || null;
      }
      this.comments[name] = comment || null;
      return this;
    };
    Enum.prototype.remove = function remove(name) {
      if (!util.isString(name))
        throw TypeError("name must be a string");
      var val = this.values[name];
      if (val == null)
        throw Error("name '" + name + "' does not exist in " + this);
      delete this.valuesById[val];
      delete this.values[name];
      delete this.comments[name];
      if (this.valuesOptions)
        delete this.valuesOptions[name];
      return this;
    };
    Enum.prototype.isReservedId = function isReservedId(id) {
      return Namespace.isReservedId(this.reserved, id);
    };
    Enum.prototype.isReservedName = function isReservedName(name) {
      return Namespace.isReservedName(this.reserved, name);
    };
  }
});

// node_modules/protobufjs/src/encoder.js
var require_encoder = __commonJS({
  "node_modules/protobufjs/src/encoder.js"(exports2, module2) {
    "use strict";
    module2.exports = encoder;
    var Enum = require_enum();
    var types = require_types();
    var util = require_util();
    function genTypePartial(gen, field, fieldIndex, ref) {
      return field.delimited ? gen("types[%i].encode(%s,w.uint32(%i)).uint32(%i)", fieldIndex, ref, (field.id << 3 | 3) >>> 0, (field.id << 3 | 4) >>> 0) : gen("types[%i].encode(%s,w.uint32(%i).fork()).ldelim()", fieldIndex, ref, (field.id << 3 | 2) >>> 0);
    }
    function encoder(mtype) {
      var gen = util.codegen(["m", "w"], mtype.name + "$encode")("if(!w)")("w=Writer.create()");
      var i, ref;
      var fields = (
        /* initializes */
        mtype.fieldsArray.slice().sort(util.compareFieldsById)
      );
      for (var i = 0; i < fields.length; ++i) {
        var field = fields[i].resolve(), index = mtype._fieldsArray.indexOf(field), type = field.resolvedType instanceof Enum ? "int32" : field.type, wireType = types.basic[type];
        ref = "m" + util.safeProp(field.name);
        if (field.map) {
          gen("if(%s!=null&&Object.hasOwnProperty.call(m,%j)){", ref, field.name)("for(var ks=Object.keys(%s),i=0;i<ks.length;++i){", ref)("w.uint32(%i).fork().uint32(%i).%s(ks[i])", (field.id << 3 | 2) >>> 0, 8 | types.mapKey[field.keyType], field.keyType);
          if (wireType === void 0) gen("types[%i].encode(%s[ks[i]],w.uint32(18).fork()).ldelim().ldelim()", index, ref);
          else gen(".uint32(%i).%s(%s[ks[i]]).ldelim()", 16 | wireType, type, ref);
          gen("}")("}");
        } else if (field.repeated) {
          gen("if(%s!=null&&%s.length){", ref, ref);
          if (field.packed && types.packed[type] !== void 0) {
            gen("w.uint32(%i).fork()", (field.id << 3 | 2) >>> 0)("for(var i=0;i<%s.length;++i)", ref)("w.%s(%s[i])", type, ref)("w.ldelim()");
          } else {
            gen("for(var i=0;i<%s.length;++i)", ref);
            if (wireType === void 0)
              genTypePartial(gen, field, index, ref + "[i]");
            else gen("w.uint32(%i).%s(%s[i])", (field.id << 3 | wireType) >>> 0, type, ref);
          }
          gen("}");
        } else {
          if (field.optional) gen("if(%s!=null&&Object.hasOwnProperty.call(m,%j))", ref, field.name);
          if (wireType === void 0)
            genTypePartial(gen, field, index, ref);
          else gen("w.uint32(%i).%s(%s)", (field.id << 3 | wireType) >>> 0, type, ref);
        }
      }
      return gen("return w");
    }
  }
});

// node_modules/protobufjs/src/index-light.js
var require_index_light = __commonJS({
  "node_modules/protobufjs/src/index-light.js"(exports2, module2) {
    "use strict";
    var protobuf = module2.exports = require_index_minimal();
    protobuf.build = "light";
    function load(filename, root, callback) {
      if (typeof root === "function") {
        callback = root;
        root = new protobuf.Root();
      } else if (!root)
        root = new protobuf.Root();
      return root.load(filename, callback);
    }
    protobuf.load = load;
    function loadSync(filename, root) {
      if (!root)
        root = new protobuf.Root();
      return root.loadSync(filename);
    }
    protobuf.loadSync = loadSync;
    protobuf.encoder = require_encoder();
    protobuf.decoder = require_decoder();
    protobuf.verifier = require_verifier();
    protobuf.converter = require_converter();
    protobuf.ReflectionObject = require_object();
    protobuf.Namespace = require_namespace();
    protobuf.Root = require_root();
    protobuf.Enum = require_enum();
    protobuf.Type = require_type();
    protobuf.Field = require_field();
    protobuf.OneOf = require_oneof();
    protobuf.MapField = require_mapfield();
    protobuf.Service = require_service2();
    protobuf.Method = require_method();
    protobuf.Message = require_message();
    protobuf.wrappers = require_wrappers();
    protobuf.types = require_types();
    protobuf.util = require_util();
    protobuf.ReflectionObject._configure(protobuf.Root);
    protobuf.Namespace._configure(protobuf.Type, protobuf.Service, protobuf.Enum);
    protobuf.Root._configure(protobuf.Type);
    protobuf.Field._configure(protobuf.Type);
  }
});

// node_modules/protobufjs/src/tokenize.js
var require_tokenize = __commonJS({
  "node_modules/protobufjs/src/tokenize.js"(exports2, module2) {
    "use strict";
    module2.exports = tokenize;
    var delimRe = /[\s{}=;:[\],'"()<>]/g;
    var stringDoubleRe = /(?:"([^"\\]*(?:\\.[^"\\]*)*)")/g;
    var stringSingleRe = /(?:'([^'\\]*(?:\\.[^'\\]*)*)')/g;
    var setCommentRe = /^ *[*/]+ */;
    var setCommentAltRe = /^\s*\*?\/*/;
    var setCommentSplitRe = /\n/g;
    var whitespaceRe = /\s/;
    var unescapeRe = /\\(.?)/g;
    var unescapeMap = {
      "0": "\0",
      "r": "\r",
      "n": "\n",
      "t": "	"
    };
    function unescape(str) {
      return str.replace(unescapeRe, function($0, $1) {
        switch ($1) {
          case "\\":
          case "":
            return $1;
          default:
            return unescapeMap[$1] || "";
        }
      });
    }
    tokenize.unescape = unescape;
    function tokenize(source, alternateCommentMode) {
      source = source.toString();
      var offset = 0, length = source.length, line = 1, lastCommentLine = 0, comments = {};
      var stack = [];
      var stringDelim = null;
      function illegal(subject) {
        return Error("illegal " + subject + " (line " + line + ")");
      }
      function readString() {
        var re = stringDelim === "'" ? stringSingleRe : stringDoubleRe;
        re.lastIndex = offset - 1;
        var match = re.exec(source);
        if (!match)
          throw illegal("string");
        offset = re.lastIndex;
        push(stringDelim);
        stringDelim = null;
        return unescape(match[1]);
      }
      function charAt(pos) {
        return source.charAt(pos);
      }
      function setComment(start, end, isLeading) {
        var comment = {
          type: source.charAt(start++),
          lineEmpty: false,
          leading: isLeading
        };
        var lookback;
        if (alternateCommentMode) {
          lookback = 2;
        } else {
          lookback = 3;
        }
        var commentOffset = start - lookback, c;
        do {
          if (--commentOffset < 0 || (c = source.charAt(commentOffset)) === "\n") {
            comment.lineEmpty = true;
            break;
          }
        } while (c === " " || c === "	");
        var lines = source.substring(start, end).split(setCommentSplitRe);
        for (var i = 0; i < lines.length; ++i)
          lines[i] = lines[i].replace(alternateCommentMode ? setCommentAltRe : setCommentRe, "").trim();
        comment.text = lines.join("\n").trim();
        comments[line] = comment;
        lastCommentLine = line;
      }
      function isDoubleSlashCommentLine(startOffset) {
        var endOffset = findEndOfLine(startOffset);
        var lineText = source.substring(startOffset, endOffset);
        var isComment = /^\s*\/\//.test(lineText);
        return isComment;
      }
      function findEndOfLine(cursor) {
        var endOffset = cursor;
        while (endOffset < length && charAt(endOffset) !== "\n") {
          endOffset++;
        }
        return endOffset;
      }
      function next() {
        if (stack.length > 0)
          return stack.shift();
        if (stringDelim)
          return readString();
        var repeat, prev, curr, start, isDoc, isLeadingComment = offset === 0;
        do {
          if (offset === length)
            return null;
          repeat = false;
          while (whitespaceRe.test(curr = charAt(offset))) {
            if (curr === "\n") {
              isLeadingComment = true;
              ++line;
            }
            if (++offset === length)
              return null;
          }
          if (charAt(offset) === "/") {
            if (++offset === length) {
              throw illegal("comment");
            }
            if (charAt(offset) === "/") {
              if (!alternateCommentMode) {
                isDoc = charAt(start = offset + 1) === "/";
                while (charAt(++offset) !== "\n") {
                  if (offset === length) {
                    return null;
                  }
                }
                ++offset;
                if (isDoc) {
                  setComment(start, offset - 1, isLeadingComment);
                  isLeadingComment = true;
                }
                ++line;
                repeat = true;
              } else {
                start = offset;
                isDoc = false;
                if (isDoubleSlashCommentLine(offset - 1)) {
                  isDoc = true;
                  do {
                    offset = findEndOfLine(offset);
                    if (offset === length) {
                      break;
                    }
                    offset++;
                    if (!isLeadingComment) {
                      break;
                    }
                  } while (isDoubleSlashCommentLine(offset));
                } else {
                  offset = Math.min(length, findEndOfLine(offset) + 1);
                }
                if (isDoc) {
                  setComment(start, offset, isLeadingComment);
                  isLeadingComment = true;
                }
                line++;
                repeat = true;
              }
            } else if ((curr = charAt(offset)) === "*") {
              start = offset + 1;
              isDoc = alternateCommentMode || charAt(start) === "*";
              do {
                if (curr === "\n") {
                  ++line;
                }
                if (++offset === length) {
                  throw illegal("comment");
                }
                prev = curr;
                curr = charAt(offset);
              } while (prev !== "*" || curr !== "/");
              ++offset;
              if (isDoc) {
                setComment(start, offset - 2, isLeadingComment);
                isLeadingComment = true;
              }
              repeat = true;
            } else {
              return "/";
            }
          }
        } while (repeat);
        var end = offset;
        delimRe.lastIndex = 0;
        var delim = delimRe.test(charAt(end++));
        if (!delim)
          while (end < length && !delimRe.test(charAt(end)))
            ++end;
        var token = source.substring(offset, offset = end);
        if (token === '"' || token === "'")
          stringDelim = token;
        return token;
      }
      function push(token) {
        stack.push(token);
      }
      function peek() {
        if (!stack.length) {
          var token = next();
          if (token === null)
            return null;
          push(token);
        }
        return stack[0];
      }
      function skip(expected, optional) {
        var actual = peek(), equals = actual === expected;
        if (equals) {
          next();
          return true;
        }
        if (!optional)
          throw illegal("token '" + actual + "', '" + expected + "' expected");
        return false;
      }
      function cmnt(trailingLine) {
        var ret = null;
        var comment;
        if (trailingLine === void 0) {
          comment = comments[line - 1];
          delete comments[line - 1];
          if (comment && (alternateCommentMode || comment.type === "*" || comment.lineEmpty)) {
            ret = comment.leading ? comment.text : null;
          }
        } else {
          if (lastCommentLine < trailingLine) {
            peek();
          }
          comment = comments[trailingLine];
          delete comments[trailingLine];
          if (comment && !comment.lineEmpty && (alternateCommentMode || comment.type === "/")) {
            ret = comment.leading ? null : comment.text;
          }
        }
        return ret;
      }
      return Object.defineProperty({
        next,
        peek,
        push,
        skip,
        cmnt
      }, "line", {
        get: function() {
          return line;
        }
      });
    }
  }
});

// node_modules/protobufjs/src/parse.js
var require_parse = __commonJS({
  "node_modules/protobufjs/src/parse.js"(exports2, module2) {
    "use strict";
    module2.exports = parse;
    parse.filename = null;
    parse.defaults = { keepCase: false };
    var tokenize = require_tokenize();
    var Root = require_root();
    var Type = require_type();
    var Field = require_field();
    var MapField = require_mapfield();
    var OneOf = require_oneof();
    var Enum = require_enum();
    var Service = require_service2();
    var Method = require_method();
    var ReflectionObject = require_object();
    var types = require_types();
    var util = require_util();
    var base10Re = /^[1-9][0-9]*$/;
    var base10NegRe = /^-?[1-9][0-9]*$/;
    var base16Re = /^0[x][0-9a-fA-F]+$/;
    var base16NegRe = /^-?0[x][0-9a-fA-F]+$/;
    var base8Re = /^0[0-7]+$/;
    var base8NegRe = /^-?0[0-7]+$/;
    var numberRe = /^(?![eE])[0-9]*(?:\.[0-9]*)?(?:[eE][+-]?[0-9]+)?$/;
    var nameRe = /^[a-zA-Z_][a-zA-Z_0-9]*$/;
    var typeRefRe = /^(?:\.?[a-zA-Z_][a-zA-Z_0-9]*)(?:\.[a-zA-Z_][a-zA-Z_0-9]*)*$/;
    function parse(source, root, options) {
      if (!(root instanceof Root)) {
        options = root;
        root = new Root();
      }
      if (!options)
        options = parse.defaults;
      var preferTrailingComment = options.preferTrailingComment || false;
      var tn = tokenize(source, options.alternateCommentMode || false), next = tn.next, push = tn.push, peek = tn.peek, skip = tn.skip, cmnt = tn.cmnt;
      var head = true, pkg, imports, weakImports, edition = "proto2";
      var ptr = root;
      var topLevelObjects = [];
      var topLevelOptions = {};
      var applyCase = options.keepCase ? function(name) {
        return name;
      } : util.camelCase;
      function resolveFileFeatures() {
        topLevelObjects.forEach((obj) => {
          obj._edition = edition;
          Object.keys(topLevelOptions).forEach((opt) => {
            if (obj.getOption(opt) !== void 0) return;
            obj.setOption(opt, topLevelOptions[opt], true);
          });
        });
      }
      function illegal(token2, name, insideTryCatch) {
        var filename = parse.filename;
        if (!insideTryCatch)
          parse.filename = null;
        return Error("illegal " + (name || "token") + " '" + token2 + "' (" + (filename ? filename + ", " : "") + "line " + tn.line + ")");
      }
      function readString() {
        var values = [], token2;
        do {
          if ((token2 = next()) !== '"' && token2 !== "'")
            throw illegal(token2);
          values.push(next());
          skip(token2);
          token2 = peek();
        } while (token2 === '"' || token2 === "'");
        return values.join("");
      }
      function readValue(acceptTypeRef) {
        var token2 = next();
        switch (token2) {
          case "'":
          case '"':
            push(token2);
            return readString();
          case "true":
          case "TRUE":
            return true;
          case "false":
          case "FALSE":
            return false;
        }
        try {
          return parseNumber(
            token2,
            /* insideTryCatch */
            true
          );
        } catch (e) {
          if (acceptTypeRef && typeRefRe.test(token2))
            return token2;
          throw illegal(token2, "value");
        }
      }
      function readRanges(target, acceptStrings) {
        var token2, start;
        do {
          if (acceptStrings && ((token2 = peek()) === '"' || token2 === "'")) {
            var str = readString();
            target.push(str);
            if (edition >= 2023) {
              throw illegal(str, "id");
            }
          } else {
            try {
              target.push([start = parseId(next()), skip("to", true) ? parseId(next()) : start]);
            } catch (err) {
              if (acceptStrings && typeRefRe.test(token2) && edition >= 2023) {
                target.push(token2);
              } else {
                throw err;
              }
            }
          }
        } while (skip(",", true));
        var dummy = { options: void 0 };
        dummy.setOption = function(name, value) {
          if (this.options === void 0) this.options = {};
          this.options[name] = value;
        };
        ifBlock(
          dummy,
          function parseRange_block(token3) {
            if (token3 === "option") {
              parseOption(dummy, token3);
              skip(";");
            } else
              throw illegal(token3);
          },
          function parseRange_line() {
            parseInlineOptions(dummy);
          }
        );
      }
      function parseNumber(token2, insideTryCatch) {
        var sign = 1;
        if (token2.charAt(0) === "-") {
          sign = -1;
          token2 = token2.substring(1);
        }
        switch (token2) {
          case "inf":
          case "INF":
          case "Inf":
            return sign * Infinity;
          case "nan":
          case "NAN":
          case "Nan":
          case "NaN":
            return NaN;
          case "0":
            return 0;
        }
        if (base10Re.test(token2))
          return sign * parseInt(token2, 10);
        if (base16Re.test(token2))
          return sign * parseInt(token2, 16);
        if (base8Re.test(token2))
          return sign * parseInt(token2, 8);
        if (numberRe.test(token2))
          return sign * parseFloat(token2);
        throw illegal(token2, "number", insideTryCatch);
      }
      function parseId(token2, acceptNegative) {
        switch (token2) {
          case "max":
          case "MAX":
          case "Max":
            return 536870911;
          case "0":
            return 0;
        }
        if (!acceptNegative && token2.charAt(0) === "-")
          throw illegal(token2, "id");
        if (base10NegRe.test(token2))
          return parseInt(token2, 10);
        if (base16NegRe.test(token2))
          return parseInt(token2, 16);
        if (base8NegRe.test(token2))
          return parseInt(token2, 8);
        throw illegal(token2, "id");
      }
      function parsePackage() {
        if (pkg !== void 0)
          throw illegal("package");
        pkg = next();
        if (!typeRefRe.test(pkg))
          throw illegal(pkg, "name");
        ptr = ptr.define(pkg);
        skip(";");
      }
      function parseImport() {
        var token2 = peek();
        var whichImports;
        switch (token2) {
          case "weak":
            whichImports = weakImports || (weakImports = []);
            next();
            break;
          case "public":
            next();
          // eslint-disable-next-line no-fallthrough
          default:
            whichImports = imports || (imports = []);
            break;
        }
        token2 = readString();
        skip(";");
        whichImports.push(token2);
      }
      function parseSyntax() {
        skip("=");
        edition = readString();
        if (edition < 2023)
          throw illegal(edition, "syntax");
        skip(";");
      }
      function parseEdition() {
        skip("=");
        edition = readString();
        const supportedEditions = ["2023"];
        if (!supportedEditions.includes(edition))
          throw illegal(edition, "edition");
        skip(";");
      }
      function parseCommon(parent, token2) {
        switch (token2) {
          case "option":
            parseOption(parent, token2);
            skip(";");
            return true;
          case "message":
            parseType(parent, token2);
            return true;
          case "enum":
            parseEnum(parent, token2);
            return true;
          case "service":
            parseService(parent, token2);
            return true;
          case "extend":
            parseExtension(parent, token2);
            return true;
        }
        return false;
      }
      function ifBlock(obj, fnIf, fnElse) {
        var trailingLine = tn.line;
        if (obj) {
          if (typeof obj.comment !== "string") {
            obj.comment = cmnt();
          }
          obj.filename = parse.filename;
        }
        if (skip("{", true)) {
          var token2;
          while ((token2 = next()) !== "}")
            fnIf(token2);
          skip(";", true);
        } else {
          if (fnElse)
            fnElse();
          skip(";");
          if (obj && (typeof obj.comment !== "string" || preferTrailingComment))
            obj.comment = cmnt(trailingLine) || obj.comment;
        }
      }
      function parseType(parent, token2) {
        if (!nameRe.test(token2 = next()))
          throw illegal(token2, "type name");
        var type = new Type(token2);
        ifBlock(type, function parseType_block(token3) {
          if (parseCommon(type, token3))
            return;
          switch (token3) {
            case "map":
              parseMapField(type, token3);
              break;
            case "required":
              if (edition !== "proto2")
                throw illegal(token3);
            /* eslint-disable no-fallthrough */
            case "repeated":
              parseField(type, token3);
              break;
            case "optional":
              if (edition === "proto3") {
                parseField(type, "proto3_optional");
              } else if (edition !== "proto2") {
                throw illegal(token3);
              } else {
                parseField(type, "optional");
              }
              break;
            case "oneof":
              parseOneOf(type, token3);
              break;
            case "extensions":
              readRanges(type.extensions || (type.extensions = []));
              break;
            case "reserved":
              readRanges(type.reserved || (type.reserved = []), true);
              break;
            default:
              if (edition === "proto2" || !typeRefRe.test(token3)) {
                throw illegal(token3);
              }
              push(token3);
              parseField(type, "optional");
              break;
          }
        });
        parent.add(type);
        if (parent === ptr) {
          topLevelObjects.push(type);
        }
      }
      function parseField(parent, rule, extend) {
        var type = next();
        if (type === "group") {
          parseGroup(parent, rule);
          return;
        }
        while (type.endsWith(".") || peek().startsWith(".")) {
          type += next();
        }
        if (!typeRefRe.test(type))
          throw illegal(type, "type");
        var name = next();
        if (!nameRe.test(name))
          throw illegal(name, "name");
        name = applyCase(name);
        skip("=");
        var field = new Field(name, parseId(next()), type, rule, extend);
        ifBlock(field, function parseField_block(token2) {
          if (token2 === "option") {
            parseOption(field, token2);
            skip(";");
          } else
            throw illegal(token2);
        }, function parseField_line() {
          parseInlineOptions(field);
        });
        if (rule === "proto3_optional") {
          var oneof = new OneOf("_" + name);
          field.setOption("proto3_optional", true);
          oneof.add(field);
          parent.add(oneof);
        } else {
          parent.add(field);
        }
        if (parent === ptr) {
          topLevelObjects.push(field);
        }
      }
      function parseGroup(parent, rule) {
        if (edition >= 2023) {
          throw illegal("group");
        }
        var name = next();
        if (!nameRe.test(name))
          throw illegal(name, "name");
        var fieldName = util.lcFirst(name);
        if (name === fieldName)
          name = util.ucFirst(name);
        skip("=");
        var id = parseId(next());
        var type = new Type(name);
        type.group = true;
        var field = new Field(fieldName, id, name, rule);
        field.filename = parse.filename;
        ifBlock(type, function parseGroup_block(token2) {
          switch (token2) {
            case "option":
              parseOption(type, token2);
              skip(";");
              break;
            case "required":
            case "repeated":
              parseField(type, token2);
              break;
            case "optional":
              if (edition === "proto3") {
                parseField(type, "proto3_optional");
              } else {
                parseField(type, "optional");
              }
              break;
            case "message":
              parseType(type, token2);
              break;
            case "enum":
              parseEnum(type, token2);
              break;
            case "reserved":
              readRanges(type.reserved || (type.reserved = []), true);
              break;
            /* istanbul ignore next */
            default:
              throw illegal(token2);
          }
        });
        parent.add(type).add(field);
      }
      function parseMapField(parent) {
        skip("<");
        var keyType = next();
        if (types.mapKey[keyType] === void 0)
          throw illegal(keyType, "type");
        skip(",");
        var valueType = next();
        if (!typeRefRe.test(valueType))
          throw illegal(valueType, "type");
        skip(">");
        var name = next();
        if (!nameRe.test(name))
          throw illegal(name, "name");
        skip("=");
        var field = new MapField(applyCase(name), parseId(next()), keyType, valueType);
        ifBlock(field, function parseMapField_block(token2) {
          if (token2 === "option") {
            parseOption(field, token2);
            skip(";");
          } else
            throw illegal(token2);
        }, function parseMapField_line() {
          parseInlineOptions(field);
        });
        parent.add(field);
      }
      function parseOneOf(parent, token2) {
        if (!nameRe.test(token2 = next()))
          throw illegal(token2, "name");
        var oneof = new OneOf(applyCase(token2));
        ifBlock(oneof, function parseOneOf_block(token3) {
          if (token3 === "option") {
            parseOption(oneof, token3);
            skip(";");
          } else {
            push(token3);
            parseField(oneof, "optional");
          }
        });
        parent.add(oneof);
      }
      function parseEnum(parent, token2) {
        if (!nameRe.test(token2 = next()))
          throw illegal(token2, "name");
        var enm = new Enum(token2);
        ifBlock(enm, function parseEnum_block(token3) {
          switch (token3) {
            case "option":
              parseOption(enm, token3);
              skip(";");
              break;
            case "reserved":
              readRanges(enm.reserved || (enm.reserved = []), true);
              if (enm.reserved === void 0) enm.reserved = [];
              break;
            default:
              parseEnumValue(enm, token3);
          }
        });
        parent.add(enm);
        if (parent === ptr) {
          topLevelObjects.push(enm);
        }
      }
      function parseEnumValue(parent, token2) {
        if (!nameRe.test(token2))
          throw illegal(token2, "name");
        skip("=");
        var value = parseId(next(), true), dummy = {
          options: void 0
        };
        dummy.getOption = function(name) {
          return this.options[name];
        };
        dummy.setOption = function(name, value2) {
          ReflectionObject.prototype.setOption.call(dummy, name, value2);
        };
        dummy.setParsedOption = function() {
          return void 0;
        };
        ifBlock(dummy, function parseEnumValue_block(token3) {
          if (token3 === "option") {
            parseOption(dummy, token3);
            skip(";");
          } else
            throw illegal(token3);
        }, function parseEnumValue_line() {
          parseInlineOptions(dummy);
        });
        parent.add(token2, value, dummy.comment, dummy.parsedOptions || dummy.options);
      }
      function parseOption(parent, token2) {
        var option;
        var propName;
        var isOption = true;
        if (token2 === "option") {
          token2 = next();
        }
        while (token2 !== "=") {
          if (token2 === "(") {
            var parensValue = next();
            skip(")");
            token2 = "(" + parensValue + ")";
          }
          if (isOption) {
            isOption = false;
            if (token2.includes(".") && !token2.includes("(")) {
              var tokens = token2.split(".");
              option = tokens[0] + ".";
              token2 = tokens[1];
              continue;
            }
            option = token2;
          } else {
            propName = propName ? propName += token2 : token2;
          }
          token2 = next();
        }
        var name = propName ? option.concat(propName) : option;
        var optionValue = parseOptionValue(parent, name);
        propName = propName && propName[0] === "." ? propName.slice(1) : propName;
        option = option && option[option.length - 1] === "." ? option.slice(0, -1) : option;
        setParsedOption(parent, option, optionValue, propName);
      }
      function parseOptionValue(parent, name) {
        if (skip("{", true)) {
          var objectResult = {};
          while (!skip("}", true)) {
            if (!nameRe.test(token = next())) {
              throw illegal(token, "name");
            }
            if (token === null) {
              throw illegal(token, "end of input");
            }
            var value;
            var propName = token;
            skip(":", true);
            if (peek() === "{") {
              value = parseOptionValue(parent, name + "." + token);
            } else if (peek() === "[") {
              value = [];
              var lastValue;
              if (skip("[", true)) {
                do {
                  lastValue = readValue(true);
                  value.push(lastValue);
                } while (skip(",", true));
                skip("]");
                if (typeof lastValue !== "undefined") {
                  setOption(parent, name + "." + token, lastValue);
                }
              }
            } else {
              value = readValue(true);
              setOption(parent, name + "." + token, value);
            }
            var prevValue = objectResult[propName];
            if (prevValue)
              value = [].concat(prevValue).concat(value);
            objectResult[propName] = value;
            skip(",", true);
            skip(";", true);
          }
          return objectResult;
        }
        var simpleValue = readValue(true);
        setOption(parent, name, simpleValue);
        return simpleValue;
      }
      function setOption(parent, name, value) {
        if (ptr === parent && /^features\./.test(name)) {
          topLevelOptions[name] = value;
          return;
        }
        if (parent.setOption)
          parent.setOption(name, value);
      }
      function setParsedOption(parent, name, value, propName) {
        if (parent.setParsedOption)
          parent.setParsedOption(name, value, propName);
      }
      function parseInlineOptions(parent) {
        if (skip("[", true)) {
          do {
            parseOption(parent, "option");
          } while (skip(",", true));
          skip("]");
        }
        return parent;
      }
      function parseService(parent, token2) {
        if (!nameRe.test(token2 = next()))
          throw illegal(token2, "service name");
        var service = new Service(token2);
        ifBlock(service, function parseService_block(token3) {
          if (parseCommon(service, token3)) {
            return;
          }
          if (token3 === "rpc")
            parseMethod(service, token3);
          else
            throw illegal(token3);
        });
        parent.add(service);
        if (parent === ptr) {
          topLevelObjects.push(service);
        }
      }
      function parseMethod(parent, token2) {
        var commentText = cmnt();
        var type = token2;
        if (!nameRe.test(token2 = next()))
          throw illegal(token2, "name");
        var name = token2, requestType, requestStream, responseType, responseStream;
        skip("(");
        if (skip("stream", true))
          requestStream = true;
        if (!typeRefRe.test(token2 = next()))
          throw illegal(token2);
        requestType = token2;
        skip(")");
        skip("returns");
        skip("(");
        if (skip("stream", true))
          responseStream = true;
        if (!typeRefRe.test(token2 = next()))
          throw illegal(token2);
        responseType = token2;
        skip(")");
        var method = new Method(name, type, requestType, responseType, requestStream, responseStream);
        method.comment = commentText;
        ifBlock(method, function parseMethod_block(token3) {
          if (token3 === "option") {
            parseOption(method, token3);
            skip(";");
          } else
            throw illegal(token3);
        });
        parent.add(method);
      }
      function parseExtension(parent, token2) {
        if (!typeRefRe.test(token2 = next()))
          throw illegal(token2, "reference");
        var reference = token2;
        ifBlock(null, function parseExtension_block(token3) {
          switch (token3) {
            case "required":
            case "repeated":
              parseField(parent, token3, reference);
              break;
            case "optional":
              if (edition === "proto3") {
                parseField(parent, "proto3_optional", reference);
              } else {
                parseField(parent, "optional", reference);
              }
              break;
            default:
              if (edition === "proto2" || !typeRefRe.test(token3))
                throw illegal(token3);
              push(token3);
              parseField(parent, "optional", reference);
              break;
          }
        });
      }
      var token;
      while ((token = next()) !== null) {
        switch (token) {
          case "package":
            if (!head)
              throw illegal(token);
            parsePackage();
            break;
          case "import":
            if (!head)
              throw illegal(token);
            parseImport();
            break;
          case "syntax":
            if (!head)
              throw illegal(token);
            parseSyntax();
            break;
          case "edition":
            if (!head)
              throw illegal(token);
            parseEdition();
            break;
          case "option":
            parseOption(ptr, token);
            skip(";", true);
            break;
          default:
            if (parseCommon(ptr, token)) {
              head = false;
              continue;
            }
            throw illegal(token);
        }
      }
      resolveFileFeatures();
      parse.filename = null;
      return {
        "package": pkg,
        "imports": imports,
        weakImports,
        root
      };
    }
  }
});

// node_modules/protobufjs/src/common.js
var require_common = __commonJS({
  "node_modules/protobufjs/src/common.js"(exports2, module2) {
    "use strict";
    module2.exports = common;
    var commonRe = /\/|\./;
    function common(name, json) {
      if (!commonRe.test(name)) {
        name = "google/protobuf/" + name + ".proto";
        json = { nested: { google: { nested: { protobuf: { nested: json } } } } };
      }
      common[name] = json;
    }
    common("any", {
      /**
       * Properties of a google.protobuf.Any message.
       * @interface IAny
       * @type {Object}
       * @property {string} [typeUrl]
       * @property {Uint8Array} [bytes]
       * @memberof common
       */
      Any: {
        fields: {
          type_url: {
            type: "string",
            id: 1
          },
          value: {
            type: "bytes",
            id: 2
          }
        }
      }
    });
    var timeType;
    common("duration", {
      /**
       * Properties of a google.protobuf.Duration message.
       * @interface IDuration
       * @type {Object}
       * @property {number|Long} [seconds]
       * @property {number} [nanos]
       * @memberof common
       */
      Duration: timeType = {
        fields: {
          seconds: {
            type: "int64",
            id: 1
          },
          nanos: {
            type: "int32",
            id: 2
          }
        }
      }
    });
    common("timestamp", {
      /**
       * Properties of a google.protobuf.Timestamp message.
       * @interface ITimestamp
       * @type {Object}
       * @property {number|Long} [seconds]
       * @property {number} [nanos]
       * @memberof common
       */
      Timestamp: timeType
    });
    common("empty", {
      /**
       * Properties of a google.protobuf.Empty message.
       * @interface IEmpty
       * @memberof common
       */
      Empty: {
        fields: {}
      }
    });
    common("struct", {
      /**
       * Properties of a google.protobuf.Struct message.
       * @interface IStruct
       * @type {Object}
       * @property {Object.<string,IValue>} [fields]
       * @memberof common
       */
      Struct: {
        fields: {
          fields: {
            keyType: "string",
            type: "Value",
            id: 1
          }
        }
      },
      /**
       * Properties of a google.protobuf.Value message.
       * @interface IValue
       * @type {Object}
       * @property {string} [kind]
       * @property {0} [nullValue]
       * @property {number} [numberValue]
       * @property {string} [stringValue]
       * @property {boolean} [boolValue]
       * @property {IStruct} [structValue]
       * @property {IListValue} [listValue]
       * @memberof common
       */
      Value: {
        oneofs: {
          kind: {
            oneof: [
              "nullValue",
              "numberValue",
              "stringValue",
              "boolValue",
              "structValue",
              "listValue"
            ]
          }
        },
        fields: {
          nullValue: {
            type: "NullValue",
            id: 1
          },
          numberValue: {
            type: "double",
            id: 2
          },
          stringValue: {
            type: "string",
            id: 3
          },
          boolValue: {
            type: "bool",
            id: 4
          },
          structValue: {
            type: "Struct",
            id: 5
          },
          listValue: {
            type: "ListValue",
            id: 6
          }
        }
      },
      NullValue: {
        values: {
          NULL_VALUE: 0
        }
      },
      /**
       * Properties of a google.protobuf.ListValue message.
       * @interface IListValue
       * @type {Object}
       * @property {Array.<IValue>} [values]
       * @memberof common
       */
      ListValue: {
        fields: {
          values: {
            rule: "repeated",
            type: "Value",
            id: 1
          }
        }
      }
    });
    common("wrappers", {
      /**
       * Properties of a google.protobuf.DoubleValue message.
       * @interface IDoubleValue
       * @type {Object}
       * @property {number} [value]
       * @memberof common
       */
      DoubleValue: {
        fields: {
          value: {
            type: "double",
            id: 1
          }
        }
      },
      /**
       * Properties of a google.protobuf.FloatValue message.
       * @interface IFloatValue
       * @type {Object}
       * @property {number} [value]
       * @memberof common
       */
      FloatValue: {
        fields: {
          value: {
            type: "float",
            id: 1
          }
        }
      },
      /**
       * Properties of a google.protobuf.Int64Value message.
       * @interface IInt64Value
       * @type {Object}
       * @property {number|Long} [value]
       * @memberof common
       */
      Int64Value: {
        fields: {
          value: {
            type: "int64",
            id: 1
          }
        }
      },
      /**
       * Properties of a google.protobuf.UInt64Value message.
       * @interface IUInt64Value
       * @type {Object}
       * @property {number|Long} [value]
       * @memberof common
       */
      UInt64Value: {
        fields: {
          value: {
            type: "uint64",
            id: 1
          }
        }
      },
      /**
       * Properties of a google.protobuf.Int32Value message.
       * @interface IInt32Value
       * @type {Object}
       * @property {number} [value]
       * @memberof common
       */
      Int32Value: {
        fields: {
          value: {
            type: "int32",
            id: 1
          }
        }
      },
      /**
       * Properties of a google.protobuf.UInt32Value message.
       * @interface IUInt32Value
       * @type {Object}
       * @property {number} [value]
       * @memberof common
       */
      UInt32Value: {
        fields: {
          value: {
            type: "uint32",
            id: 1
          }
        }
      },
      /**
       * Properties of a google.protobuf.BoolValue message.
       * @interface IBoolValue
       * @type {Object}
       * @property {boolean} [value]
       * @memberof common
       */
      BoolValue: {
        fields: {
          value: {
            type: "bool",
            id: 1
          }
        }
      },
      /**
       * Properties of a google.protobuf.StringValue message.
       * @interface IStringValue
       * @type {Object}
       * @property {string} [value]
       * @memberof common
       */
      StringValue: {
        fields: {
          value: {
            type: "string",
            id: 1
          }
        }
      },
      /**
       * Properties of a google.protobuf.BytesValue message.
       * @interface IBytesValue
       * @type {Object}
       * @property {Uint8Array} [value]
       * @memberof common
       */
      BytesValue: {
        fields: {
          value: {
            type: "bytes",
            id: 1
          }
        }
      }
    });
    common("field_mask", {
      /**
       * Properties of a google.protobuf.FieldMask message.
       * @interface IDoubleValue
       * @type {Object}
       * @property {number} [value]
       * @memberof common
       */
      FieldMask: {
        fields: {
          paths: {
            rule: "repeated",
            type: "string",
            id: 1
          }
        }
      }
    });
    common.get = function get(file) {
      return common[file] || null;
    };
  }
});

// node_modules/protobufjs/src/index.js
var require_src = __commonJS({
  "node_modules/protobufjs/src/index.js"(exports2, module2) {
    "use strict";
    var protobuf = module2.exports = require_index_light();
    protobuf.build = "full";
    protobuf.tokenize = require_tokenize();
    protobuf.parse = require_parse();
    protobuf.common = require_common();
    protobuf.Root._configure(protobuf.Type, protobuf.parse, protobuf.common);
  }
});

// node_modules/protobufjs/index.js
var require_protobufjs = __commonJS({
  "node_modules/protobufjs/index.js"(exports2, module2) {
    "use strict";
    module2.exports = require_src();
  }
});

// src/third-party/WARemoteDebugProtobuf.js
var require_WARemoteDebugProtobuf = __commonJS({
  "src/third-party/WARemoteDebugProtobuf.js"(exports2, module2) {
    "use strict";
    var $protobuf = require_protobufjs();
    var $Reader = $protobuf.Reader;
    var $Writer = $protobuf.Writer;
    var $util = $protobuf.util;
    var $root = $protobuf.roots["default"] || ($protobuf.roots["default"] = {});
    $root.mmbizwxadevremote = (function() {
      var mmbizwxadevremote = {};
      mmbizwxadevremote.WARemoteDebug_DataFormat = (function() {
        function WARemoteDebug_DataFormat(properties) {
          if (properties) {
            for (var keys = Object.keys(properties), i = 0; i < keys.length; ++i)
              if (properties[keys[i]] != null)
                this[keys[i]] = properties[keys[i]];
          }
        }
        WARemoteDebug_DataFormat.prototype.cmd = 0;
        WARemoteDebug_DataFormat.prototype.uuid = "";
        WARemoteDebug_DataFormat.prototype.data = $util.newBuffer([]);
        WARemoteDebug_DataFormat.create = function create(properties) {
          return new WARemoteDebug_DataFormat(properties);
        };
        WARemoteDebug_DataFormat.encode = function encode(message, writer) {
          if (!writer)
            writer = $Writer.create();
          if (message.cmd != null && message.hasOwnProperty("cmd"))
            writer.uint32(
              /* id 1, wireType 0 =*/
              8
            ).uint32(message.cmd);
          if (message.uuid != null && message.hasOwnProperty("uuid"))
            writer.uint32(
              /* id 2, wireType 2 =*/
              18
            ).string(message.uuid);
          if (message.data != null && message.hasOwnProperty("data"))
            writer.uint32(
              /* id 3, wireType 2 =*/
              26
            ).bytes(message.data);
          return writer;
        };
        WARemoteDebug_DataFormat.encodeDelimited = function encodeDelimited(message, writer) {
          return this.encode(message, writer).ldelim();
        };
        WARemoteDebug_DataFormat.decode = function decode(reader, length) {
          if (!(reader instanceof $Reader))
            reader = $Reader.create(reader);
          var end = length === void 0 ? reader.len : reader.pos + length, message = new $root.mmbizwxadevremote.WARemoteDebug_DataFormat();
          while (reader.pos < end) {
            var tag = reader.uint32();
            switch (tag >>> 3) {
              case 1:
                message.cmd = reader.uint32();
                break;
              case 2:
                message.uuid = reader.string();
                break;
              case 3:
                message.data = reader.bytes();
                break;
              default:
                reader.skipType(tag & 7);
                break;
            }
          }
          return message;
        };
        WARemoteDebug_DataFormat.decodeDelimited = function decodeDelimited(reader) {
          if (!(reader instanceof $Reader))
            reader = new $Reader(reader);
          return this.decode(reader, reader.uint32());
        };
        WARemoteDebug_DataFormat.verify = function verify(message) {
          if (typeof message !== "object" || message === null)
            return "object expected";
          if (message.cmd != null && message.hasOwnProperty("cmd")) {
            if (!$util.isInteger(message.cmd))
              return "cmd: integer expected";
          }
          if (message.uuid != null && message.hasOwnProperty("uuid")) {
            if (!$util.isString(message.uuid))
              return "uuid: string expected";
          }
          if (message.data != null && message.hasOwnProperty("data")) {
            if (!(message.data && typeof message.data.length === "number" || $util.isString(message.data)))
              return "data: buffer expected";
          }
          return null;
        };
        WARemoteDebug_DataFormat.fromObject = function fromObject(object) {
          if (object instanceof $root.mmbizwxadevremote.WARemoteDebug_DataFormat)
            return object;
          var message = new $root.mmbizwxadevremote.WARemoteDebug_DataFormat();
          if (object.cmd != null)
            message.cmd = object.cmd >>> 0;
          if (object.uuid != null)
            message.uuid = String(object.uuid);
          if (object.data != null) {
            if (typeof object.data === "string")
              $util.base64.decode(object.data, message.data = $util.newBuffer($util.base64.length(object.data)), 0);
            else if (object.data.length)
              message.data = object.data;
          }
          return message;
        };
        WARemoteDebug_DataFormat.toObject = function toObject(message, options) {
          if (!options)
            options = {};
          var object = {};
          if (options.defaults) {
            object.cmd = 0;
            object.uuid = "";
            object.data = options.bytes === String ? "" : [];
          }
          if (message.cmd != null && message.hasOwnProperty("cmd"))
            object.cmd = message.cmd;
          if (message.uuid != null && message.hasOwnProperty("uuid"))
            object.uuid = message.uuid;
          if (message.data != null && message.hasOwnProperty("data"))
            object.data = options.bytes === String ? $util.base64.encode(message.data, 0, message.data.length) : options.bytes === Array ? Array.prototype.slice.call(message.data) : message.data;
          return object;
        };
        WARemoteDebug_DataFormat.prototype.toJSON = function toJSON() {
          return this.constructor.toObject(this, $protobuf.util.toJSONOptions);
        };
        return WARemoteDebug_DataFormat;
      })();
      mmbizwxadevremote.WARemoteDebug_BaseReq = (function() {
        function WARemoteDebug_BaseReq(properties) {
          if (properties) {
            for (var keys = Object.keys(properties), i = 0; i < keys.length; ++i)
              if (properties[keys[i]] != null)
                this[keys[i]] = properties[keys[i]];
          }
        }
        WARemoteDebug_BaseReq.prototype.clientVersion = 0;
        WARemoteDebug_BaseReq.create = function create(properties) {
          return new WARemoteDebug_BaseReq(properties);
        };
        WARemoteDebug_BaseReq.encode = function encode(message, writer) {
          if (!writer)
            writer = $Writer.create();
          if (message.clientVersion != null && message.hasOwnProperty("clientVersion"))
            writer.uint32(
              /* id 1, wireType 0 =*/
              8
            ).uint32(message.clientVersion);
          return writer;
        };
        WARemoteDebug_BaseReq.encodeDelimited = function encodeDelimited(message, writer) {
          return this.encode(message, writer).ldelim();
        };
        WARemoteDebug_BaseReq.decode = function decode(reader, length) {
          if (!(reader instanceof $Reader))
            reader = $Reader.create(reader);
          var end = length === void 0 ? reader.len : reader.pos + length, message = new $root.mmbizwxadevremote.WARemoteDebug_BaseReq();
          while (reader.pos < end) {
            var tag = reader.uint32();
            switch (tag >>> 3) {
              case 1:
                message.clientVersion = reader.uint32();
                break;
              default:
                reader.skipType(tag & 7);
                break;
            }
          }
          return message;
        };
        WARemoteDebug_BaseReq.decodeDelimited = function decodeDelimited(reader) {
          if (!(reader instanceof $Reader))
            reader = new $Reader(reader);
          return this.decode(reader, reader.uint32());
        };
        WARemoteDebug_BaseReq.verify = function verify(message) {
          if (typeof message !== "object" || message === null)
            return "object expected";
          if (message.clientVersion != null && message.hasOwnProperty("clientVersion")) {
            if (!$util.isInteger(message.clientVersion))
              return "clientVersion: integer expected";
          }
          return null;
        };
        WARemoteDebug_BaseReq.fromObject = function fromObject(object) {
          if (object instanceof $root.mmbizwxadevremote.WARemoteDebug_BaseReq)
            return object;
          var message = new $root.mmbizwxadevremote.WARemoteDebug_BaseReq();
          if (object.clientVersion != null)
            message.clientVersion = object.clientVersion >>> 0;
          return message;
        };
        WARemoteDebug_BaseReq.toObject = function toObject(message, options) {
          if (!options)
            options = {};
          var object = {};
          if (options.defaults)
            object.clientVersion = 0;
          if (message.clientVersion != null && message.hasOwnProperty("clientVersion"))
            object.clientVersion = message.clientVersion;
          return object;
        };
        WARemoteDebug_BaseReq.prototype.toJSON = function toJSON() {
          return this.constructor.toObject(this, $protobuf.util.toJSONOptions);
        };
        return WARemoteDebug_BaseReq;
      })();
      mmbizwxadevremote.WARemoteDebug_BaseResp = (function() {
        function WARemoteDebug_BaseResp(properties) {
          if (properties) {
            for (var keys = Object.keys(properties), i = 0; i < keys.length; ++i)
              if (properties[keys[i]] != null)
                this[keys[i]] = properties[keys[i]];
          }
        }
        WARemoteDebug_BaseResp.prototype.errcode = 0;
        WARemoteDebug_BaseResp.prototype.errmsg = "";
        WARemoteDebug_BaseResp.create = function create(properties) {
          return new WARemoteDebug_BaseResp(properties);
        };
        WARemoteDebug_BaseResp.encode = function encode(message, writer) {
          if (!writer)
            writer = $Writer.create();
          if (message.errcode != null && message.hasOwnProperty("errcode"))
            writer.uint32(
              /* id 1, wireType 0 =*/
              8
            ).int32(message.errcode);
          if (message.errmsg != null && message.hasOwnProperty("errmsg"))
            writer.uint32(
              /* id 2, wireType 2 =*/
              18
            ).string(message.errmsg);
          return writer;
        };
        WARemoteDebug_BaseResp.encodeDelimited = function encodeDelimited(message, writer) {
          return this.encode(message, writer).ldelim();
        };
        WARemoteDebug_BaseResp.decode = function decode(reader, length) {
          if (!(reader instanceof $Reader))
            reader = $Reader.create(reader);
          var end = length === void 0 ? reader.len : reader.pos + length, message = new $root.mmbizwxadevremote.WARemoteDebug_BaseResp();
          while (reader.pos < end) {
            var tag = reader.uint32();
            switch (tag >>> 3) {
              case 1:
                message.errcode = reader.int32();
                break;
              case 2:
                message.errmsg = reader.string();
                break;
              default:
                reader.skipType(tag & 7);
                break;
            }
          }
          return message;
        };
        WARemoteDebug_BaseResp.decodeDelimited = function decodeDelimited(reader) {
          if (!(reader instanceof $Reader))
            reader = new $Reader(reader);
          return this.decode(reader, reader.uint32());
        };
        WARemoteDebug_BaseResp.verify = function verify(message) {
          if (typeof message !== "object" || message === null)
            return "object expected";
          if (message.errcode != null && message.hasOwnProperty("errcode")) {
            if (!$util.isInteger(message.errcode))
              return "errcode: integer expected";
          }
          if (message.errmsg != null && message.hasOwnProperty("errmsg")) {
            if (!$util.isString(message.errmsg))
              return "errmsg: string expected";
          }
          return null;
        };
        WARemoteDebug_BaseResp.fromObject = function fromObject(object) {
          if (object instanceof $root.mmbizwxadevremote.WARemoteDebug_BaseResp)
            return object;
          var message = new $root.mmbizwxadevremote.WARemoteDebug_BaseResp();
          if (object.errcode != null)
            message.errcode = object.errcode | 0;
          if (object.errmsg != null)
            message.errmsg = String(object.errmsg);
          return message;
        };
        WARemoteDebug_BaseResp.toObject = function toObject(message, options) {
          if (!options)
            options = {};
          var object = {};
          if (options.defaults) {
            object.errcode = 0;
            object.errmsg = "";
          }
          if (message.errcode != null && message.hasOwnProperty("errcode"))
            object.errcode = message.errcode;
          if (message.errmsg != null && message.hasOwnProperty("errmsg"))
            object.errmsg = message.errmsg;
          return object;
        };
        WARemoteDebug_BaseResp.prototype.toJSON = function toJSON() {
          return this.constructor.toObject(this, $protobuf.util.toJSONOptions);
        };
        return WARemoteDebug_BaseResp;
      })();
      mmbizwxadevremote.WARemoteDebug_CommReq = (function() {
        function WARemoteDebug_CommReq(properties) {
          if (properties) {
            for (var keys = Object.keys(properties), i = 0; i < keys.length; ++i)
              if (properties[keys[i]] != null)
                this[keys[i]] = properties[keys[i]];
          }
        }
        WARemoteDebug_CommReq.prototype.baseRequest = null;
        WARemoteDebug_CommReq.create = function create(properties) {
          return new WARemoteDebug_CommReq(properties);
        };
        WARemoteDebug_CommReq.encode = function encode(message, writer) {
          if (!writer)
            writer = $Writer.create();
          $root.mmbizwxadevremote.WARemoteDebug_BaseReq.encode(message.baseRequest, writer.uint32(
            /* id 1, wireType 2 =*/
            10
          ).fork()).ldelim();
          return writer;
        };
        WARemoteDebug_CommReq.encodeDelimited = function encodeDelimited(message, writer) {
          return this.encode(message, writer).ldelim();
        };
        WARemoteDebug_CommReq.decode = function decode(reader, length) {
          if (!(reader instanceof $Reader))
            reader = $Reader.create(reader);
          var end = length === void 0 ? reader.len : reader.pos + length, message = new $root.mmbizwxadevremote.WARemoteDebug_CommReq();
          while (reader.pos < end) {
            var tag = reader.uint32();
            switch (tag >>> 3) {
              case 1:
                message.baseRequest = $root.mmbizwxadevremote.WARemoteDebug_BaseReq.decode(reader, reader.uint32());
                break;
              default:
                reader.skipType(tag & 7);
                break;
            }
          }
          if (!message.hasOwnProperty("baseRequest"))
            throw $util.ProtocolError("missing required 'baseRequest'", {
              instance: message
            });
          return message;
        };
        WARemoteDebug_CommReq.decodeDelimited = function decodeDelimited(reader) {
          if (!(reader instanceof $Reader))
            reader = new $Reader(reader);
          return this.decode(reader, reader.uint32());
        };
        WARemoteDebug_CommReq.verify = function verify(message) {
          if (typeof message !== "object" || message === null)
            return "object expected";
          var error = $root.mmbizwxadevremote.WARemoteDebug_BaseReq.verify(message.baseRequest);
          if (error)
            return "baseRequest." + error;
          return null;
        };
        WARemoteDebug_CommReq.fromObject = function fromObject(object) {
          if (object instanceof $root.mmbizwxadevremote.WARemoteDebug_CommReq)
            return object;
          var message = new $root.mmbizwxadevremote.WARemoteDebug_CommReq();
          if (object.baseRequest != null) {
            if (typeof object.baseRequest !== "object")
              throw TypeError(".mmbizwxadevremote.WARemoteDebug_CommReq.baseRequest: object expected");
            message.baseRequest = $root.mmbizwxadevremote.WARemoteDebug_BaseReq.fromObject(object.baseRequest);
          }
          return message;
        };
        WARemoteDebug_CommReq.toObject = function toObject(message, options) {
          if (!options)
            options = {};
          var object = {};
          if (options.defaults)
            object.baseRequest = null;
          if (message.baseRequest != null && message.hasOwnProperty("baseRequest"))
            object.baseRequest = $root.mmbizwxadevremote.WARemoteDebug_BaseReq.toObject(message.baseRequest, options);
          return object;
        };
        WARemoteDebug_CommReq.prototype.toJSON = function toJSON() {
          return this.constructor.toObject(this, $protobuf.util.toJSONOptions);
        };
        return WARemoteDebug_CommReq;
      })();
      mmbizwxadevremote.WARemoteDebug_CommResp = (function() {
        function WARemoteDebug_CommResp(properties) {
          if (properties) {
            for (var keys = Object.keys(properties), i = 0; i < keys.length; ++i)
              if (properties[keys[i]] != null)
                this[keys[i]] = properties[keys[i]];
          }
        }
        WARemoteDebug_CommResp.prototype.baseResponse = null;
        WARemoteDebug_CommResp.create = function create(properties) {
          return new WARemoteDebug_CommResp(properties);
        };
        WARemoteDebug_CommResp.encode = function encode(message, writer) {
          if (!writer)
            writer = $Writer.create();
          $root.mmbizwxadevremote.WARemoteDebug_BaseResp.encode(message.baseResponse, writer.uint32(
            /* id 1, wireType 2 =*/
            10
          ).fork()).ldelim();
          return writer;
        };
        WARemoteDebug_CommResp.encodeDelimited = function encodeDelimited(message, writer) {
          return this.encode(message, writer).ldelim();
        };
        WARemoteDebug_CommResp.decode = function decode(reader, length) {
          if (!(reader instanceof $Reader))
            reader = $Reader.create(reader);
          var end = length === void 0 ? reader.len : reader.pos + length, message = new $root.mmbizwxadevremote.WARemoteDebug_CommResp();
          while (reader.pos < end) {
            var tag = reader.uint32();
            switch (tag >>> 3) {
              case 1:
                message.baseResponse = $root.mmbizwxadevremote.WARemoteDebug_BaseResp.decode(reader, reader.uint32());
                break;
              default:
                reader.skipType(tag & 7);
                break;
            }
          }
          if (!message.hasOwnProperty("baseResponse"))
            throw $util.ProtocolError("missing required 'baseResponse'", {
              instance: message
            });
          return message;
        };
        WARemoteDebug_CommResp.decodeDelimited = function decodeDelimited(reader) {
          if (!(reader instanceof $Reader))
            reader = new $Reader(reader);
          return this.decode(reader, reader.uint32());
        };
        WARemoteDebug_CommResp.verify = function verify(message) {
          if (typeof message !== "object" || message === null)
            return "object expected";
          var error = $root.mmbizwxadevremote.WARemoteDebug_BaseResp.verify(message.baseResponse);
          if (error)
            return "baseResponse." + error;
          return null;
        };
        WARemoteDebug_CommResp.fromObject = function fromObject(object) {
          if (object instanceof $root.mmbizwxadevremote.WARemoteDebug_CommResp)
            return object;
          var message = new $root.mmbizwxadevremote.WARemoteDebug_CommResp();
          if (object.baseResponse != null) {
            if (typeof object.baseResponse !== "object")
              throw TypeError(".mmbizwxadevremote.WARemoteDebug_CommResp.baseResponse: object expected");
            message.baseResponse = $root.mmbizwxadevremote.WARemoteDebug_BaseResp.fromObject(object.baseResponse);
          }
          return message;
        };
        WARemoteDebug_CommResp.toObject = function toObject(message, options) {
          if (!options)
            options = {};
          var object = {};
          if (options.defaults)
            object.baseResponse = null;
          if (message.baseResponse != null && message.hasOwnProperty("baseResponse"))
            object.baseResponse = $root.mmbizwxadevremote.WARemoteDebug_BaseResp.toObject(message.baseResponse, options);
          return object;
        };
        WARemoteDebug_CommResp.prototype.toJSON = function toJSON() {
          return this.constructor.toObject(this, $protobuf.util.toJSONOptions);
        };
        return WARemoteDebug_CommResp;
      })();
      mmbizwxadevremote.WARemoteDebug_DebugMessage = (function() {
        function WARemoteDebug_DebugMessage(properties) {
          if (properties) {
            for (var keys = Object.keys(properties), i = 0; i < keys.length; ++i)
              if (properties[keys[i]] != null)
                this[keys[i]] = properties[keys[i]];
          }
        }
        WARemoteDebug_DebugMessage.prototype.seq = 0;
        WARemoteDebug_DebugMessage.prototype.after = 0;
        WARemoteDebug_DebugMessage.prototype.category = "";
        WARemoteDebug_DebugMessage.prototype.data = $util.newBuffer([]);
        WARemoteDebug_DebugMessage.prototype.compressAlgo = 0;
        WARemoteDebug_DebugMessage.prototype.originalSize = 0;
        WARemoteDebug_DebugMessage.create = function create(properties) {
          return new WARemoteDebug_DebugMessage(properties);
        };
        WARemoteDebug_DebugMessage.encode = function encode(message, writer) {
          if (!writer)
            writer = $Writer.create();
          if (message.seq != null && message.hasOwnProperty("seq"))
            writer.uint32(
              /* id 1, wireType 0 =*/
              8
            ).uint32(message.seq);
          if (message.after != null && message.hasOwnProperty("after"))
            writer.uint32(
              /* id 2, wireType 0 =*/
              16
            ).uint32(message.after);
          if (message.category != null && message.hasOwnProperty("category"))
            writer.uint32(
              /* id 3, wireType 2 =*/
              26
            ).string(message.category);
          if (message.data != null && message.hasOwnProperty("data"))
            writer.uint32(
              /* id 4, wireType 2 =*/
              34
            ).bytes(message.data);
          if (message.compressAlgo != null && message.hasOwnProperty("compressAlgo"))
            writer.uint32(
              /* id 5, wireType 0 =*/
              40
            ).uint32(message.compressAlgo);
          if (message.originalSize != null && message.hasOwnProperty("originalSize"))
            writer.uint32(
              /* id 6, wireType 0 =*/
              48
            ).uint32(message.originalSize);
          return writer;
        };
        WARemoteDebug_DebugMessage.encodeDelimited = function encodeDelimited(message, writer) {
          return this.encode(message, writer).ldelim();
        };
        WARemoteDebug_DebugMessage.decode = function decode(reader, length) {
          if (!(reader instanceof $Reader))
            reader = $Reader.create(reader);
          var end = length === void 0 ? reader.len : reader.pos + length, message = new $root.mmbizwxadevremote.WARemoteDebug_DebugMessage();
          while (reader.pos < end) {
            var tag = reader.uint32();
            switch (tag >>> 3) {
              case 1:
                message.seq = reader.uint32();
                break;
              case 2:
                message.after = reader.uint32();
                break;
              case 3:
                message.category = reader.string();
                break;
              case 4:
                message.data = reader.bytes();
                break;
              case 5:
                message.compressAlgo = reader.uint32();
                break;
              case 6:
                message.originalSize = reader.uint32();
                break;
              default:
                reader.skipType(tag & 7);
                break;
            }
          }
          return message;
        };
        WARemoteDebug_DebugMessage.decodeDelimited = function decodeDelimited(reader) {
          if (!(reader instanceof $Reader))
            reader = new $Reader(reader);
          return this.decode(reader, reader.uint32());
        };
        WARemoteDebug_DebugMessage.verify = function verify(message) {
          if (typeof message !== "object" || message === null)
            return "object expected";
          if (message.seq != null && message.hasOwnProperty("seq")) {
            if (!$util.isInteger(message.seq))
              return "seq: integer expected";
          }
          if (message.after != null && message.hasOwnProperty("after")) {
            if (!$util.isInteger(message.after))
              return "after: integer expected";
          }
          if (message.category != null && message.hasOwnProperty("category")) {
            if (!$util.isString(message.category))
              return "category: string expected";
          }
          if (message.data != null && message.hasOwnProperty("data")) {
            if (!(message.data && typeof message.data.length === "number" || $util.isString(message.data)))
              return "data: buffer expected";
          }
          if (message.compressAlgo != null && message.hasOwnProperty("compressAlgo")) {
            if (!$util.isInteger(message.compressAlgo))
              return "compressAlgo: integer expected";
          }
          if (message.originalSize != null && message.hasOwnProperty("originalSize")) {
            if (!$util.isInteger(message.originalSize))
              return "originalSize: integer expected";
          }
          return null;
        };
        WARemoteDebug_DebugMessage.fromObject = function fromObject(object) {
          if (object instanceof $root.mmbizwxadevremote.WARemoteDebug_DebugMessage)
            return object;
          var message = new $root.mmbizwxadevremote.WARemoteDebug_DebugMessage();
          if (object.seq != null)
            message.seq = object.seq >>> 0;
          if (object.after != null)
            message.after = object.after >>> 0;
          if (object.category != null)
            message.category = String(object.category);
          if (object.data != null) {
            if (typeof object.data === "string")
              $util.base64.decode(object.data, message.data = $util.newBuffer($util.base64.length(object.data)), 0);
            else if (object.data.length)
              message.data = object.data;
          }
          if (object.compressAlgo != null)
            message.compressAlgo = object.compressAlgo >>> 0;
          if (object.originalSize != null)
            message.originalSize = object.originalSize >>> 0;
          return message;
        };
        WARemoteDebug_DebugMessage.toObject = function toObject(message, options) {
          if (!options)
            options = {};
          var object = {};
          if (options.defaults) {
            object.seq = 0;
            object.after = 0;
            object.category = "";
            object.data = options.bytes === String ? "" : [];
            object.compressAlgo = 0;
            object.originalSize = 0;
          }
          if (message.seq != null && message.hasOwnProperty("seq"))
            object.seq = message.seq;
          if (message.after != null && message.hasOwnProperty("after"))
            object.after = message.after;
          if (message.category != null && message.hasOwnProperty("category"))
            object.category = message.category;
          if (message.data != null && message.hasOwnProperty("data"))
            object.data = options.bytes === String ? $util.base64.encode(message.data, 0, message.data.length) : options.bytes === Array ? Array.prototype.slice.call(message.data) : message.data;
          if (message.compressAlgo != null && message.hasOwnProperty("compressAlgo"))
            object.compressAlgo = message.compressAlgo;
          if (message.originalSize != null && message.hasOwnProperty("originalSize"))
            object.originalSize = message.originalSize;
          return object;
        };
        WARemoteDebug_DebugMessage.prototype.toJSON = function toJSON() {
          return this.constructor.toObject(this, $protobuf.util.toJSONOptions);
        };
        return WARemoteDebug_DebugMessage;
      })();
      mmbizwxadevremote.WARemoteDebug_SendDebugMessageReq = (function() {
        function WARemoteDebug_SendDebugMessageReq(properties) {
          this.debugMessageList = [];
          if (properties) {
            for (var keys = Object.keys(properties), i = 0; i < keys.length; ++i)
              if (properties[keys[i]] != null)
                this[keys[i]] = properties[keys[i]];
          }
        }
        WARemoteDebug_SendDebugMessageReq.prototype.baseRequest = null;
        WARemoteDebug_SendDebugMessageReq.prototype.debugMessageList = $util.emptyArray;
        WARemoteDebug_SendDebugMessageReq.prototype.recvAck = 0;
        WARemoteDebug_SendDebugMessageReq.create = function create(properties) {
          return new WARemoteDebug_SendDebugMessageReq(properties);
        };
        WARemoteDebug_SendDebugMessageReq.encode = function encode(message, writer) {
          if (!writer)
            writer = $Writer.create();
          $root.mmbizwxadevremote.WARemoteDebug_BaseReq.encode(message.baseRequest, writer.uint32(
            /* id 1, wireType 2 =*/
            10
          ).fork()).ldelim();
          if (message.debugMessageList != null && message.debugMessageList.length)
            for (var i = 0; i < message.debugMessageList.length; ++i)
              $root.mmbizwxadevremote.WARemoteDebug_DebugMessage.encode(message.debugMessageList[i], writer.uint32(
                /* id 2, wireType 2 =*/
                18
              ).fork()).ldelim();
          if (message.recvAck != null && message.hasOwnProperty("recvAck"))
            writer.uint32(
              /* id 3, wireType 0 =*/
              24
            ).uint32(message.recvAck);
          return writer;
        };
        WARemoteDebug_SendDebugMessageReq.encodeDelimited = function encodeDelimited(message, writer) {
          return this.encode(message, writer).ldelim();
        };
        WARemoteDebug_SendDebugMessageReq.decode = function decode(reader, length) {
          if (!(reader instanceof $Reader))
            reader = $Reader.create(reader);
          var end = length === void 0 ? reader.len : reader.pos + length, message = new $root.mmbizwxadevremote.WARemoteDebug_SendDebugMessageReq();
          while (reader.pos < end) {
            var tag = reader.uint32();
            switch (tag >>> 3) {
              case 1:
                message.baseRequest = $root.mmbizwxadevremote.WARemoteDebug_BaseReq.decode(reader, reader.uint32());
                break;
              case 2:
                if (!(message.debugMessageList && message.debugMessageList.length))
                  message.debugMessageList = [];
                message.debugMessageList.push($root.mmbizwxadevremote.WARemoteDebug_DebugMessage.decode(reader, reader.uint32()));
                break;
              case 3:
                message.recvAck = reader.uint32();
                break;
              default:
                reader.skipType(tag & 7);
                break;
            }
          }
          if (!message.hasOwnProperty("baseRequest"))
            throw $util.ProtocolError("missing required 'baseRequest'", {
              instance: message
            });
          return message;
        };
        WARemoteDebug_SendDebugMessageReq.decodeDelimited = function decodeDelimited(reader) {
          if (!(reader instanceof $Reader))
            reader = new $Reader(reader);
          return this.decode(reader, reader.uint32());
        };
        WARemoteDebug_SendDebugMessageReq.verify = function verify(message) {
          if (typeof message !== "object" || message === null)
            return "object expected";
          var error = $root.mmbizwxadevremote.WARemoteDebug_BaseReq.verify(message.baseRequest);
          if (error)
            return "baseRequest." + error;
          if (message.debugMessageList != null && message.hasOwnProperty("debugMessageList")) {
            if (!Array.isArray(message.debugMessageList))
              return "debugMessageList: array expected";
            for (var i = 0; i < message.debugMessageList.length; ++i) {
              error = $root.mmbizwxadevremote.WARemoteDebug_DebugMessage.verify(message.debugMessageList[i]);
              if (error)
                return "debugMessageList." + error;
            }
          }
          if (message.recvAck != null && message.hasOwnProperty("recvAck")) {
            if (!$util.isInteger(message.recvAck))
              return "recvAck: integer expected";
          }
          return null;
        };
        WARemoteDebug_SendDebugMessageReq.fromObject = function fromObject(object) {
          if (object instanceof $root.mmbizwxadevremote.WARemoteDebug_SendDebugMessageReq)
            return object;
          var message = new $root.mmbizwxadevremote.WARemoteDebug_SendDebugMessageReq();
          if (object.baseRequest != null) {
            if (typeof object.baseRequest !== "object")
              throw TypeError(".mmbizwxadevremote.WARemoteDebug_SendDebugMessageReq.baseRequest: object expected");
            message.baseRequest = $root.mmbizwxadevremote.WARemoteDebug_BaseReq.fromObject(object.baseRequest);
          }
          if (object.debugMessageList) {
            if (!Array.isArray(object.debugMessageList))
              throw TypeError(".mmbizwxadevremote.WARemoteDebug_SendDebugMessageReq.debugMessageList: array expected");
            message.debugMessageList = [];
            for (var i = 0; i < object.debugMessageList.length; ++i) {
              if (typeof object.debugMessageList[i] !== "object")
                throw TypeError(".mmbizwxadevremote.WARemoteDebug_SendDebugMessageReq.debugMessageList: object expected");
              message.debugMessageList[i] = $root.mmbizwxadevremote.WARemoteDebug_DebugMessage.fromObject(object.debugMessageList[i]);
            }
          }
          if (object.recvAck != null)
            message.recvAck = object.recvAck >>> 0;
          return message;
        };
        WARemoteDebug_SendDebugMessageReq.toObject = function toObject(message, options) {
          if (!options)
            options = {};
          var object = {};
          if (options.arrays || options.defaults)
            object.debugMessageList = [];
          if (options.defaults) {
            object.baseRequest = null;
            object.recvAck = 0;
          }
          if (message.baseRequest != null && message.hasOwnProperty("baseRequest"))
            object.baseRequest = $root.mmbizwxadevremote.WARemoteDebug_BaseReq.toObject(message.baseRequest, options);
          if (message.debugMessageList && message.debugMessageList.length) {
            object.debugMessageList = [];
            for (var j = 0; j < message.debugMessageList.length; ++j)
              object.debugMessageList[j] = $root.mmbizwxadevremote.WARemoteDebug_DebugMessage.toObject(message.debugMessageList[j], options);
          }
          if (message.recvAck != null && message.hasOwnProperty("recvAck"))
            object.recvAck = message.recvAck;
          return object;
        };
        WARemoteDebug_SendDebugMessageReq.prototype.toJSON = function toJSON() {
          return this.constructor.toObject(this, $protobuf.util.toJSONOptions);
        };
        return WARemoteDebug_SendDebugMessageReq;
      })();
      mmbizwxadevremote.WARemoteDebug_SendDebugMessageResp = (function() {
        function WARemoteDebug_SendDebugMessageResp(properties) {
          if (properties) {
            for (var keys = Object.keys(properties), i = 0; i < keys.length; ++i)
              if (properties[keys[i]] != null)
                this[keys[i]] = properties[keys[i]];
          }
        }
        WARemoteDebug_SendDebugMessageResp.prototype.baseResponse = null;
        WARemoteDebug_SendDebugMessageResp.prototype.sendAck = 0;
        WARemoteDebug_SendDebugMessageResp.create = function create(properties) {
          return new WARemoteDebug_SendDebugMessageResp(properties);
        };
        WARemoteDebug_SendDebugMessageResp.encode = function encode(message, writer) {
          if (!writer)
            writer = $Writer.create();
          $root.mmbizwxadevremote.WARemoteDebug_BaseResp.encode(message.baseResponse, writer.uint32(
            /* id 1, wireType 2 =*/
            10
          ).fork()).ldelim();
          if (message.sendAck != null && message.hasOwnProperty("sendAck"))
            writer.uint32(
              /* id 2, wireType 0 =*/
              16
            ).uint32(message.sendAck);
          return writer;
        };
        WARemoteDebug_SendDebugMessageResp.encodeDelimited = function encodeDelimited(message, writer) {
          return this.encode(message, writer).ldelim();
        };
        WARemoteDebug_SendDebugMessageResp.decode = function decode(reader, length) {
          if (!(reader instanceof $Reader))
            reader = $Reader.create(reader);
          var end = length === void 0 ? reader.len : reader.pos + length, message = new $root.mmbizwxadevremote.WARemoteDebug_SendDebugMessageResp();
          while (reader.pos < end) {
            var tag = reader.uint32();
            switch (tag >>> 3) {
              case 1:
                message.baseResponse = $root.mmbizwxadevremote.WARemoteDebug_BaseResp.decode(reader, reader.uint32());
                break;
              case 2:
                message.sendAck = reader.uint32();
                break;
              default:
                reader.skipType(tag & 7);
                break;
            }
          }
          if (!message.hasOwnProperty("baseResponse"))
            throw $util.ProtocolError("missing required 'baseResponse'", {
              instance: message
            });
          return message;
        };
        WARemoteDebug_SendDebugMessageResp.decodeDelimited = function decodeDelimited(reader) {
          if (!(reader instanceof $Reader))
            reader = new $Reader(reader);
          return this.decode(reader, reader.uint32());
        };
        WARemoteDebug_SendDebugMessageResp.verify = function verify(message) {
          if (typeof message !== "object" || message === null)
            return "object expected";
          var error = $root.mmbizwxadevremote.WARemoteDebug_BaseResp.verify(message.baseResponse);
          if (error)
            return "baseResponse." + error;
          if (message.sendAck != null && message.hasOwnProperty("sendAck")) {
            if (!$util.isInteger(message.sendAck))
              return "sendAck: integer expected";
          }
          return null;
        };
        WARemoteDebug_SendDebugMessageResp.fromObject = function fromObject(object) {
          if (object instanceof $root.mmbizwxadevremote.WARemoteDebug_SendDebugMessageResp)
            return object;
          var message = new $root.mmbizwxadevremote.WARemoteDebug_SendDebugMessageResp();
          if (object.baseResponse != null) {
            if (typeof object.baseResponse !== "object")
              throw TypeError(".mmbizwxadevremote.WARemoteDebug_SendDebugMessageResp.baseResponse: object expected");
            message.baseResponse = $root.mmbizwxadevremote.WARemoteDebug_BaseResp.fromObject(object.baseResponse);
          }
          if (object.sendAck != null)
            message.sendAck = object.sendAck >>> 0;
          return message;
        };
        WARemoteDebug_SendDebugMessageResp.toObject = function toObject(message, options) {
          if (!options)
            options = {};
          var object = {};
          if (options.defaults) {
            object.baseResponse = null;
            object.sendAck = 0;
          }
          if (message.baseResponse != null && message.hasOwnProperty("baseResponse"))
            object.baseResponse = $root.mmbizwxadevremote.WARemoteDebug_BaseResp.toObject(message.baseResponse, options);
          if (message.sendAck != null && message.hasOwnProperty("sendAck"))
            object.sendAck = message.sendAck;
          return object;
        };
        WARemoteDebug_SendDebugMessageResp.prototype.toJSON = function toJSON() {
          return this.constructor.toObject(this, $protobuf.util.toJSONOptions);
        };
        return WARemoteDebug_SendDebugMessageResp;
      })();
      mmbizwxadevremote.WARemoteDebug_NewSendDebugMessageReq = (function() {
        function WARemoteDebug_NewSendDebugMessageReq(properties) {
          this.debugMessageList = [];
          if (properties) {
            for (var keys = Object.keys(properties), i = 0; i < keys.length; ++i)
              if (properties[keys[i]] != null)
                this[keys[i]] = properties[keys[i]];
          }
        }
        WARemoteDebug_NewSendDebugMessageReq.prototype.baseRequest = null;
        WARemoteDebug_NewSendDebugMessageReq.prototype.debugMessageList = $util.emptyArray;
        WARemoteDebug_NewSendDebugMessageReq.prototype.recvAck = 0;
        WARemoteDebug_NewSendDebugMessageReq.create = function create(properties) {
          return new WARemoteDebug_NewSendDebugMessageReq(properties);
        };
        WARemoteDebug_NewSendDebugMessageReq.encode = function encode(message, writer) {
          if (!writer)
            writer = $Writer.create();
          $root.mmbizwxadevremote.WARemoteDebug_BaseReq.encode(message.baseRequest, writer.uint32(
            /* id 1, wireType 2 =*/
            10
          ).fork()).ldelim();
          if (message.debugMessageList != null && message.debugMessageList.length)
            for (var i = 0; i < message.debugMessageList.length; ++i)
              $root.mmbizwxadevremote.WARemoteDebug_DebugMessage.encode(message.debugMessageList[i], writer.uint32(
                /* id 2, wireType 2 =*/
                18
              ).fork()).ldelim();
          if (message.recvAck != null && message.hasOwnProperty("recvAck"))
            writer.uint32(
              /* id 3, wireType 0 =*/
              24
            ).uint32(message.recvAck);
          return writer;
        };
        WARemoteDebug_NewSendDebugMessageReq.encodeDelimited = function encodeDelimited(message, writer) {
          return this.encode(message, writer).ldelim();
        };
        WARemoteDebug_NewSendDebugMessageReq.decode = function decode(reader, length) {
          if (!(reader instanceof $Reader))
            reader = $Reader.create(reader);
          var end = length === void 0 ? reader.len : reader.pos + length, message = new $root.mmbizwxadevremote.WARemoteDebug_NewSendDebugMessageReq();
          while (reader.pos < end) {
            var tag = reader.uint32();
            switch (tag >>> 3) {
              case 1:
                message.baseRequest = $root.mmbizwxadevremote.WARemoteDebug_BaseReq.decode(reader, reader.uint32());
                break;
              case 2:
                if (!(message.debugMessageList && message.debugMessageList.length))
                  message.debugMessageList = [];
                message.debugMessageList.push($root.mmbizwxadevremote.WARemoteDebug_DebugMessage.decode(reader, reader.uint32()));
                break;
              case 3:
                message.recvAck = reader.uint32();
                break;
              default:
                reader.skipType(tag & 7);
                break;
            }
          }
          if (!message.hasOwnProperty("baseRequest"))
            throw $util.ProtocolError("missing required 'baseRequest'", {
              instance: message
            });
          return message;
        };
        WARemoteDebug_NewSendDebugMessageReq.decodeDelimited = function decodeDelimited(reader) {
          if (!(reader instanceof $Reader))
            reader = new $Reader(reader);
          return this.decode(reader, reader.uint32());
        };
        WARemoteDebug_NewSendDebugMessageReq.verify = function verify(message) {
          if (typeof message !== "object" || message === null)
            return "object expected";
          var error = $root.mmbizwxadevremote.WARemoteDebug_BaseReq.verify(message.baseRequest);
          if (error)
            return "baseRequest." + error;
          if (message.debugMessageList != null && message.hasOwnProperty("debugMessageList")) {
            if (!Array.isArray(message.debugMessageList))
              return "debugMessageList: array expected";
            for (var i = 0; i < message.debugMessageList.length; ++i) {
              error = $root.mmbizwxadevremote.WARemoteDebug_DebugMessage.verify(message.debugMessageList[i]);
              if (error)
                return "debugMessageList." + error;
            }
          }
          if (message.recvAck != null && message.hasOwnProperty("recvAck")) {
            if (!$util.isInteger(message.recvAck))
              return "recvAck: integer expected";
          }
          return null;
        };
        WARemoteDebug_NewSendDebugMessageReq.fromObject = function fromObject(object) {
          if (object instanceof $root.mmbizwxadevremote.WARemoteDebug_NewSendDebugMessageReq)
            return object;
          var message = new $root.mmbizwxadevremote.WARemoteDebug_NewSendDebugMessageReq();
          if (object.baseRequest != null) {
            if (typeof object.baseRequest !== "object")
              throw TypeError(".mmbizwxadevremote.WARemoteDebug_NewSendDebugMessageReq.baseRequest: object expected");
            message.baseRequest = $root.mmbizwxadevremote.WARemoteDebug_BaseReq.fromObject(object.baseRequest);
          }
          if (object.debugMessageList) {
            if (!Array.isArray(object.debugMessageList))
              throw TypeError(".mmbizwxadevremote.WARemoteDebug_NewSendDebugMessageReq.debugMessageList: array expected");
            message.debugMessageList = [];
            for (var i = 0; i < object.debugMessageList.length; ++i) {
              if (typeof object.debugMessageList[i] !== "object")
                throw TypeError(".mmbizwxadevremote.WARemoteDebug_NewSendDebugMessageReq.debugMessageList: object expected");
              message.debugMessageList[i] = $root.mmbizwxadevremote.WARemoteDebug_DebugMessage.fromObject(object.debugMessageList[i]);
            }
          }
          if (object.recvAck != null)
            message.recvAck = object.recvAck >>> 0;
          return message;
        };
        WARemoteDebug_NewSendDebugMessageReq.toObject = function toObject(message, options) {
          if (!options)
            options = {};
          var object = {};
          if (options.arrays || options.defaults)
            object.debugMessageList = [];
          if (options.defaults) {
            object.baseRequest = null;
            object.recvAck = 0;
          }
          if (message.baseRequest != null && message.hasOwnProperty("baseRequest"))
            object.baseRequest = $root.mmbizwxadevremote.WARemoteDebug_BaseReq.toObject(message.baseRequest, options);
          if (message.debugMessageList && message.debugMessageList.length) {
            object.debugMessageList = [];
            for (var j = 0; j < message.debugMessageList.length; ++j)
              object.debugMessageList[j] = $root.mmbizwxadevremote.WARemoteDebug_DebugMessage.toObject(message.debugMessageList[j], options);
          }
          if (message.recvAck != null && message.hasOwnProperty("recvAck"))
            object.recvAck = message.recvAck;
          return object;
        };
        WARemoteDebug_NewSendDebugMessageReq.prototype.toJSON = function toJSON() {
          return this.constructor.toObject(this, $protobuf.util.toJSONOptions);
        };
        return WARemoteDebug_NewSendDebugMessageReq;
      })();
      mmbizwxadevremote.WARemoteDebug_NewSendDebugMessageResp = (function() {
        function WARemoteDebug_NewSendDebugMessageResp(properties) {
          if (properties) {
            for (var keys = Object.keys(properties), i = 0; i < keys.length; ++i)
              if (properties[keys[i]] != null)
                this[keys[i]] = properties[keys[i]];
          }
        }
        WARemoteDebug_NewSendDebugMessageResp.prototype.baseResponse = null;
        WARemoteDebug_NewSendDebugMessageResp.prototype.minAck = 0;
        WARemoteDebug_NewSendDebugMessageResp.prototype.maxAck = 0;
        WARemoteDebug_NewSendDebugMessageResp.create = function create(properties) {
          return new WARemoteDebug_NewSendDebugMessageResp(properties);
        };
        WARemoteDebug_NewSendDebugMessageResp.encode = function encode(message, writer) {
          if (!writer)
            writer = $Writer.create();
          $root.mmbizwxadevremote.WARemoteDebug_BaseResp.encode(message.baseResponse, writer.uint32(
            /* id 1, wireType 2 =*/
            10
          ).fork()).ldelim();
          if (message.minAck != null && message.hasOwnProperty("minAck"))
            writer.uint32(
              /* id 2, wireType 0 =*/
              16
            ).uint32(message.minAck);
          if (message.maxAck != null && message.hasOwnProperty("maxAck"))
            writer.uint32(
              /* id 3, wireType 0 =*/
              24
            ).uint32(message.maxAck);
          return writer;
        };
        WARemoteDebug_NewSendDebugMessageResp.encodeDelimited = function encodeDelimited(message, writer) {
          return this.encode(message, writer).ldelim();
        };
        WARemoteDebug_NewSendDebugMessageResp.decode = function decode(reader, length) {
          if (!(reader instanceof $Reader))
            reader = $Reader.create(reader);
          var end = length === void 0 ? reader.len : reader.pos + length, message = new $root.mmbizwxadevremote.WARemoteDebug_NewSendDebugMessageResp();
          while (reader.pos < end) {
            var tag = reader.uint32();
            switch (tag >>> 3) {
              case 1:
                message.baseResponse = $root.mmbizwxadevremote.WARemoteDebug_BaseResp.decode(reader, reader.uint32());
                break;
              case 2:
                message.minAck = reader.uint32();
                break;
              case 3:
                message.maxAck = reader.uint32();
                break;
              default:
                reader.skipType(tag & 7);
                break;
            }
          }
          if (!message.hasOwnProperty("baseResponse"))
            throw $util.ProtocolError("missing required 'baseResponse'", {
              instance: message
            });
          return message;
        };
        WARemoteDebug_NewSendDebugMessageResp.decodeDelimited = function decodeDelimited(reader) {
          if (!(reader instanceof $Reader))
            reader = new $Reader(reader);
          return this.decode(reader, reader.uint32());
        };
        WARemoteDebug_NewSendDebugMessageResp.verify = function verify(message) {
          if (typeof message !== "object" || message === null)
            return "object expected";
          var error = $root.mmbizwxadevremote.WARemoteDebug_BaseResp.verify(message.baseResponse);
          if (error)
            return "baseResponse." + error;
          if (message.minAck != null && message.hasOwnProperty("minAck")) {
            if (!$util.isInteger(message.minAck))
              return "minAck: integer expected";
          }
          if (message.maxAck != null && message.hasOwnProperty("maxAck")) {
            if (!$util.isInteger(message.maxAck))
              return "maxAck: integer expected";
          }
          return null;
        };
        WARemoteDebug_NewSendDebugMessageResp.fromObject = function fromObject(object) {
          if (object instanceof $root.mmbizwxadevremote.WARemoteDebug_NewSendDebugMessageResp)
            return object;
          var message = new $root.mmbizwxadevremote.WARemoteDebug_NewSendDebugMessageResp();
          if (object.baseResponse != null) {
            if (typeof object.baseResponse !== "object")
              throw TypeError(".mmbizwxadevremote.WARemoteDebug_NewSendDebugMessageResp.baseResponse: object expected");
            message.baseResponse = $root.mmbizwxadevremote.WARemoteDebug_BaseResp.fromObject(object.baseResponse);
          }
          if (object.minAck != null)
            message.minAck = object.minAck >>> 0;
          if (object.maxAck != null)
            message.maxAck = object.maxAck >>> 0;
          return message;
        };
        WARemoteDebug_NewSendDebugMessageResp.toObject = function toObject(message, options) {
          if (!options)
            options = {};
          var object = {};
          if (options.defaults) {
            object.baseResponse = null;
            object.minAck = 0;
            object.maxAck = 0;
          }
          if (message.baseResponse != null && message.hasOwnProperty("baseResponse"))
            object.baseResponse = $root.mmbizwxadevremote.WARemoteDebug_BaseResp.toObject(message.baseResponse, options);
          if (message.minAck != null && message.hasOwnProperty("minAck"))
            object.minAck = message.minAck;
          if (message.maxAck != null && message.hasOwnProperty("maxAck"))
            object.maxAck = message.maxAck;
          return object;
        };
        WARemoteDebug_NewSendDebugMessageResp.prototype.toJSON = function toJSON() {
          return this.constructor.toObject(this, $protobuf.util.toJSONOptions);
        };
        return WARemoteDebug_NewSendDebugMessageResp;
      })();
      mmbizwxadevremote.WARemoteDebug_MessageNotify = (function() {
        function WARemoteDebug_MessageNotify(properties) {
          this.debugMessageList = [];
          if (properties) {
            for (var keys = Object.keys(properties), i = 0; i < keys.length; ++i)
              if (properties[keys[i]] != null)
                this[keys[i]] = properties[keys[i]];
          }
        }
        WARemoteDebug_MessageNotify.prototype.debugMessageList = $util.emptyArray;
        WARemoteDebug_MessageNotify.create = function create(properties) {
          return new WARemoteDebug_MessageNotify(properties);
        };
        WARemoteDebug_MessageNotify.encode = function encode(message, writer) {
          if (!writer)
            writer = $Writer.create();
          if (message.debugMessageList != null && message.debugMessageList.length)
            for (var i = 0; i < message.debugMessageList.length; ++i)
              $root.mmbizwxadevremote.WARemoteDebug_DebugMessage.encode(message.debugMessageList[i], writer.uint32(
                /* id 1, wireType 2 =*/
                10
              ).fork()).ldelim();
          return writer;
        };
        WARemoteDebug_MessageNotify.encodeDelimited = function encodeDelimited(message, writer) {
          return this.encode(message, writer).ldelim();
        };
        WARemoteDebug_MessageNotify.decode = function decode(reader, length) {
          if (!(reader instanceof $Reader))
            reader = $Reader.create(reader);
          var end = length === void 0 ? reader.len : reader.pos + length, message = new $root.mmbizwxadevremote.WARemoteDebug_MessageNotify();
          while (reader.pos < end) {
            var tag = reader.uint32();
            switch (tag >>> 3) {
              case 1:
                if (!(message.debugMessageList && message.debugMessageList.length))
                  message.debugMessageList = [];
                message.debugMessageList.push($root.mmbizwxadevremote.WARemoteDebug_DebugMessage.decode(reader, reader.uint32()));
                break;
              default:
                reader.skipType(tag & 7);
                break;
            }
          }
          return message;
        };
        WARemoteDebug_MessageNotify.decodeDelimited = function decodeDelimited(reader) {
          if (!(reader instanceof $Reader))
            reader = new $Reader(reader);
          return this.decode(reader, reader.uint32());
        };
        WARemoteDebug_MessageNotify.verify = function verify(message) {
          if (typeof message !== "object" || message === null)
            return "object expected";
          if (message.debugMessageList != null && message.hasOwnProperty("debugMessageList")) {
            if (!Array.isArray(message.debugMessageList))
              return "debugMessageList: array expected";
            for (var i = 0; i < message.debugMessageList.length; ++i) {
              var error = $root.mmbizwxadevremote.WARemoteDebug_DebugMessage.verify(message.debugMessageList[i]);
              if (error)
                return "debugMessageList." + error;
            }
          }
          return null;
        };
        WARemoteDebug_MessageNotify.fromObject = function fromObject(object) {
          if (object instanceof $root.mmbizwxadevremote.WARemoteDebug_MessageNotify)
            return object;
          var message = new $root.mmbizwxadevremote.WARemoteDebug_MessageNotify();
          if (object.debugMessageList) {
            if (!Array.isArray(object.debugMessageList))
              throw TypeError(".mmbizwxadevremote.WARemoteDebug_MessageNotify.debugMessageList: array expected");
            message.debugMessageList = [];
            for (var i = 0; i < object.debugMessageList.length; ++i) {
              if (typeof object.debugMessageList[i] !== "object")
                throw TypeError(".mmbizwxadevremote.WARemoteDebug_MessageNotify.debugMessageList: object expected");
              message.debugMessageList[i] = $root.mmbizwxadevremote.WARemoteDebug_DebugMessage.fromObject(object.debugMessageList[i]);
            }
          }
          return message;
        };
        WARemoteDebug_MessageNotify.toObject = function toObject(message, options) {
          if (!options)
            options = {};
          var object = {};
          if (options.arrays || options.defaults)
            object.debugMessageList = [];
          if (message.debugMessageList && message.debugMessageList.length) {
            object.debugMessageList = [];
            for (var j = 0; j < message.debugMessageList.length; ++j)
              object.debugMessageList[j] = $root.mmbizwxadevremote.WARemoteDebug_DebugMessage.toObject(message.debugMessageList[j], options);
          }
          return object;
        };
        WARemoteDebug_MessageNotify.prototype.toJSON = function toJSON() {
          return this.constructor.toObject(this, $protobuf.util.toJSONOptions);
        };
        return WARemoteDebug_MessageNotify;
      })();
      mmbizwxadevremote.WARemoteDebug_MessageNotifyResp = (function() {
        function WARemoteDebug_MessageNotifyResp(properties) {
          if (properties) {
            for (var keys = Object.keys(properties), i = 0; i < keys.length; ++i)
              if (properties[keys[i]] != null)
                this[keys[i]] = properties[keys[i]];
          }
        }
        WARemoteDebug_MessageNotifyResp.prototype.recvAck = 0;
        WARemoteDebug_MessageNotifyResp.create = function create(properties) {
          return new WARemoteDebug_MessageNotifyResp(properties);
        };
        WARemoteDebug_MessageNotifyResp.encode = function encode(message, writer) {
          if (!writer)
            writer = $Writer.create();
          if (message.recvAck != null && message.hasOwnProperty("recvAck"))
            writer.uint32(
              /* id 1, wireType 0 =*/
              8
            ).uint32(message.recvAck);
          return writer;
        };
        WARemoteDebug_MessageNotifyResp.encodeDelimited = function encodeDelimited(message, writer) {
          return this.encode(message, writer).ldelim();
        };
        WARemoteDebug_MessageNotifyResp.decode = function decode(reader, length) {
          if (!(reader instanceof $Reader))
            reader = $Reader.create(reader);
          var end = length === void 0 ? reader.len : reader.pos + length, message = new $root.mmbizwxadevremote.WARemoteDebug_MessageNotifyResp();
          while (reader.pos < end) {
            var tag = reader.uint32();
            switch (tag >>> 3) {
              case 1:
                message.recvAck = reader.uint32();
                break;
              default:
                reader.skipType(tag & 7);
                break;
            }
          }
          return message;
        };
        WARemoteDebug_MessageNotifyResp.decodeDelimited = function decodeDelimited(reader) {
          if (!(reader instanceof $Reader))
            reader = new $Reader(reader);
          return this.decode(reader, reader.uint32());
        };
        WARemoteDebug_MessageNotifyResp.verify = function verify(message) {
          if (typeof message !== "object" || message === null)
            return "object expected";
          if (message.recvAck != null && message.hasOwnProperty("recvAck")) {
            if (!$util.isInteger(message.recvAck))
              return "recvAck: integer expected";
          }
          return null;
        };
        WARemoteDebug_MessageNotifyResp.fromObject = function fromObject(object) {
          if (object instanceof $root.mmbizwxadevremote.WARemoteDebug_MessageNotifyResp)
            return object;
          var message = new $root.mmbizwxadevremote.WARemoteDebug_MessageNotifyResp();
          if (object.recvAck != null)
            message.recvAck = object.recvAck >>> 0;
          return message;
        };
        WARemoteDebug_MessageNotifyResp.toObject = function toObject(message, options) {
          if (!options)
            options = {};
          var object = {};
          if (options.defaults)
            object.recvAck = 0;
          if (message.recvAck != null && message.hasOwnProperty("recvAck"))
            object.recvAck = message.recvAck;
          return object;
        };
        WARemoteDebug_MessageNotifyResp.prototype.toJSON = function toJSON() {
          return this.constructor.toObject(this, $protobuf.util.toJSONOptions);
        };
        return WARemoteDebug_MessageNotifyResp;
      })();
      mmbizwxadevremote.WARemoteDebug_EventNotify = (function() {
        function WARemoteDebug_EventNotify(properties) {
          if (properties) {
            for (var keys = Object.keys(properties), i = 0; i < keys.length; ++i)
              if (properties[keys[i]] != null)
                this[keys[i]] = properties[keys[i]];
          }
        }
        WARemoteDebug_EventNotify.create = function create(properties) {
          return new WARemoteDebug_EventNotify(properties);
        };
        WARemoteDebug_EventNotify.encode = function encode(message, writer) {
          if (!writer)
            writer = $Writer.create();
          return writer;
        };
        WARemoteDebug_EventNotify.encodeDelimited = function encodeDelimited(message, writer) {
          return this.encode(message, writer).ldelim();
        };
        WARemoteDebug_EventNotify.decode = function decode(reader, length) {
          if (!(reader instanceof $Reader))
            reader = $Reader.create(reader);
          var end = length === void 0 ? reader.len : reader.pos + length, message = new $root.mmbizwxadevremote.WARemoteDebug_EventNotify();
          while (reader.pos < end) {
            var tag = reader.uint32();
            switch (tag >>> 3) {
              default:
                reader.skipType(tag & 7);
                break;
            }
          }
          return message;
        };
        WARemoteDebug_EventNotify.decodeDelimited = function decodeDelimited(reader) {
          if (!(reader instanceof $Reader))
            reader = new $Reader(reader);
          return this.decode(reader, reader.uint32());
        };
        WARemoteDebug_EventNotify.verify = function verify(message) {
          if (typeof message !== "object" || message === null)
            return "object expected";
          return null;
        };
        WARemoteDebug_EventNotify.fromObject = function fromObject(object) {
          if (object instanceof $root.mmbizwxadevremote.WARemoteDebug_EventNotify)
            return object;
          return new $root.mmbizwxadevremote.WARemoteDebug_EventNotify();
        };
        WARemoteDebug_EventNotify.toObject = function toObject() {
          return {};
        };
        WARemoteDebug_EventNotify.prototype.toJSON = function toJSON() {
          return this.constructor.toObject(this, $protobuf.util.toJSONOptions);
        };
        return WARemoteDebug_EventNotify;
      })();
      mmbizwxadevremote.WARemoteDebug_EventNotifyResp = (function() {
        function WARemoteDebug_EventNotifyResp(properties) {
          if (properties) {
            for (var keys = Object.keys(properties), i = 0; i < keys.length; ++i)
              if (properties[keys[i]] != null)
                this[keys[i]] = properties[keys[i]];
          }
        }
        WARemoteDebug_EventNotifyResp.create = function create(properties) {
          return new WARemoteDebug_EventNotifyResp(properties);
        };
        WARemoteDebug_EventNotifyResp.encode = function encode(message, writer) {
          if (!writer)
            writer = $Writer.create();
          return writer;
        };
        WARemoteDebug_EventNotifyResp.encodeDelimited = function encodeDelimited(message, writer) {
          return this.encode(message, writer).ldelim();
        };
        WARemoteDebug_EventNotifyResp.decode = function decode(reader, length) {
          if (!(reader instanceof $Reader))
            reader = $Reader.create(reader);
          var end = length === void 0 ? reader.len : reader.pos + length, message = new $root.mmbizwxadevremote.WARemoteDebug_EventNotifyResp();
          while (reader.pos < end) {
            var tag = reader.uint32();
            switch (tag >>> 3) {
              default:
                reader.skipType(tag & 7);
                break;
            }
          }
          return message;
        };
        WARemoteDebug_EventNotifyResp.decodeDelimited = function decodeDelimited(reader) {
          if (!(reader instanceof $Reader))
            reader = new $Reader(reader);
          return this.decode(reader, reader.uint32());
        };
        WARemoteDebug_EventNotifyResp.verify = function verify(message) {
          if (typeof message !== "object" || message === null)
            return "object expected";
          return null;
        };
        WARemoteDebug_EventNotifyResp.fromObject = function fromObject(object) {
          if (object instanceof $root.mmbizwxadevremote.WARemoteDebug_EventNotifyResp)
            return object;
          return new $root.mmbizwxadevremote.WARemoteDebug_EventNotifyResp();
        };
        WARemoteDebug_EventNotifyResp.toObject = function toObject() {
          return {};
        };
        WARemoteDebug_EventNotifyResp.prototype.toJSON = function toJSON() {
          return this.constructor.toObject(this, $protobuf.util.toJSONOptions);
        };
        return WARemoteDebug_EventNotifyResp;
      })();
      mmbizwxadevremote.WARemoteDebug_WxHeartBeatReq = (function() {
        function WARemoteDebug_WxHeartBeatReq(properties) {
          if (properties) {
            for (var keys = Object.keys(properties), i = 0; i < keys.length; ++i)
              if (properties[keys[i]] != null)
                this[keys[i]] = properties[keys[i]];
          }
        }
        WARemoteDebug_WxHeartBeatReq.prototype.baseRequest = null;
        WARemoteDebug_WxHeartBeatReq.prototype.recvAck = 0;
        WARemoteDebug_WxHeartBeatReq.create = function create(properties) {
          return new WARemoteDebug_WxHeartBeatReq(properties);
        };
        WARemoteDebug_WxHeartBeatReq.encode = function encode(message, writer) {
          if (!writer)
            writer = $Writer.create();
          $root.mmbizwxadevremote.WARemoteDebug_BaseReq.encode(message.baseRequest, writer.uint32(
            /* id 1, wireType 2 =*/
            10
          ).fork()).ldelim();
          if (message.recvAck != null && message.hasOwnProperty("recvAck"))
            writer.uint32(
              /* id 2, wireType 0 =*/
              16
            ).uint32(message.recvAck);
          return writer;
        };
        WARemoteDebug_WxHeartBeatReq.encodeDelimited = function encodeDelimited(message, writer) {
          return this.encode(message, writer).ldelim();
        };
        WARemoteDebug_WxHeartBeatReq.decode = function decode(reader, length) {
          if (!(reader instanceof $Reader))
            reader = $Reader.create(reader);
          var end = length === void 0 ? reader.len : reader.pos + length, message = new $root.mmbizwxadevremote.WARemoteDebug_WxHeartBeatReq();
          while (reader.pos < end) {
            var tag = reader.uint32();
            switch (tag >>> 3) {
              case 1:
                message.baseRequest = $root.mmbizwxadevremote.WARemoteDebug_BaseReq.decode(reader, reader.uint32());
                break;
              case 2:
                message.recvAck = reader.uint32();
                break;
              default:
                reader.skipType(tag & 7);
                break;
            }
          }
          if (!message.hasOwnProperty("baseRequest"))
            throw $util.ProtocolError("missing required 'baseRequest'", {
              instance: message
            });
          return message;
        };
        WARemoteDebug_WxHeartBeatReq.decodeDelimited = function decodeDelimited(reader) {
          if (!(reader instanceof $Reader))
            reader = new $Reader(reader);
          return this.decode(reader, reader.uint32());
        };
        WARemoteDebug_WxHeartBeatReq.verify = function verify(message) {
          if (typeof message !== "object" || message === null)
            return "object expected";
          var error = $root.mmbizwxadevremote.WARemoteDebug_BaseReq.verify(message.baseRequest);
          if (error)
            return "baseRequest." + error;
          if (message.recvAck != null && message.hasOwnProperty("recvAck")) {
            if (!$util.isInteger(message.recvAck))
              return "recvAck: integer expected";
          }
          return null;
        };
        WARemoteDebug_WxHeartBeatReq.fromObject = function fromObject(object) {
          if (object instanceof $root.mmbizwxadevremote.WARemoteDebug_WxHeartBeatReq)
            return object;
          var message = new $root.mmbizwxadevremote.WARemoteDebug_WxHeartBeatReq();
          if (object.baseRequest != null) {
            if (typeof object.baseRequest !== "object")
              throw TypeError(".mmbizwxadevremote.WARemoteDebug_WxHeartBeatReq.baseRequest: object expected");
            message.baseRequest = $root.mmbizwxadevremote.WARemoteDebug_BaseReq.fromObject(object.baseRequest);
          }
          if (object.recvAck != null)
            message.recvAck = object.recvAck >>> 0;
          return message;
        };
        WARemoteDebug_WxHeartBeatReq.toObject = function toObject(message, options) {
          if (!options)
            options = {};
          var object = {};
          if (options.defaults) {
            object.baseRequest = null;
            object.recvAck = 0;
          }
          if (message.baseRequest != null && message.hasOwnProperty("baseRequest"))
            object.baseRequest = $root.mmbizwxadevremote.WARemoteDebug_BaseReq.toObject(message.baseRequest, options);
          if (message.recvAck != null && message.hasOwnProperty("recvAck"))
            object.recvAck = message.recvAck;
          return object;
        };
        WARemoteDebug_WxHeartBeatReq.prototype.toJSON = function toJSON() {
          return this.constructor.toObject(this, $protobuf.util.toJSONOptions);
        };
        return WARemoteDebug_WxHeartBeatReq;
      })();
      mmbizwxadevremote.WARemoteDebug_WxHeartBeatResp = (function() {
        function WARemoteDebug_WxHeartBeatResp(properties) {
          if (properties) {
            for (var keys = Object.keys(properties), i = 0; i < keys.length; ++i)
              if (properties[keys[i]] != null)
                this[keys[i]] = properties[keys[i]];
          }
        }
        WARemoteDebug_WxHeartBeatResp.prototype.baseResponse = null;
        WARemoteDebug_WxHeartBeatResp.create = function create(properties) {
          return new WARemoteDebug_WxHeartBeatResp(properties);
        };
        WARemoteDebug_WxHeartBeatResp.encode = function encode(message, writer) {
          if (!writer)
            writer = $Writer.create();
          $root.mmbizwxadevremote.WARemoteDebug_BaseResp.encode(message.baseResponse, writer.uint32(
            /* id 1, wireType 2 =*/
            10
          ).fork()).ldelim();
          return writer;
        };
        WARemoteDebug_WxHeartBeatResp.encodeDelimited = function encodeDelimited(message, writer) {
          return this.encode(message, writer).ldelim();
        };
        WARemoteDebug_WxHeartBeatResp.decode = function decode(reader, length) {
          if (!(reader instanceof $Reader))
            reader = $Reader.create(reader);
          var end = length === void 0 ? reader.len : reader.pos + length, message = new $root.mmbizwxadevremote.WARemoteDebug_WxHeartBeatResp();
          while (reader.pos < end) {
            var tag = reader.uint32();
            switch (tag >>> 3) {
              case 1:
                message.baseResponse = $root.mmbizwxadevremote.WARemoteDebug_BaseResp.decode(reader, reader.uint32());
                break;
              default:
                reader.skipType(tag & 7);
                break;
            }
          }
          if (!message.hasOwnProperty("baseResponse"))
            throw $util.ProtocolError("missing required 'baseResponse'", {
              instance: message
            });
          return message;
        };
        WARemoteDebug_WxHeartBeatResp.decodeDelimited = function decodeDelimited(reader) {
          if (!(reader instanceof $Reader))
            reader = new $Reader(reader);
          return this.decode(reader, reader.uint32());
        };
        WARemoteDebug_WxHeartBeatResp.verify = function verify(message) {
          if (typeof message !== "object" || message === null)
            return "object expected";
          var error = $root.mmbizwxadevremote.WARemoteDebug_BaseResp.verify(message.baseResponse);
          if (error)
            return "baseResponse." + error;
          return null;
        };
        WARemoteDebug_WxHeartBeatResp.fromObject = function fromObject(object) {
          if (object instanceof $root.mmbizwxadevremote.WARemoteDebug_WxHeartBeatResp)
            return object;
          var message = new $root.mmbizwxadevremote.WARemoteDebug_WxHeartBeatResp();
          if (object.baseResponse != null) {
            if (typeof object.baseResponse !== "object")
              throw TypeError(".mmbizwxadevremote.WARemoteDebug_WxHeartBeatResp.baseResponse: object expected");
            message.baseResponse = $root.mmbizwxadevremote.WARemoteDebug_BaseResp.fromObject(object.baseResponse);
          }
          return message;
        };
        WARemoteDebug_WxHeartBeatResp.toObject = function toObject(message, options) {
          if (!options)
            options = {};
          var object = {};
          if (options.defaults)
            object.baseResponse = null;
          if (message.baseResponse != null && message.hasOwnProperty("baseResponse"))
            object.baseResponse = $root.mmbizwxadevremote.WARemoteDebug_BaseResp.toObject(message.baseResponse, options);
          return object;
        };
        WARemoteDebug_WxHeartBeatResp.prototype.toJSON = function toJSON() {
          return this.constructor.toObject(this, $protobuf.util.toJSONOptions);
        };
        return WARemoteDebug_WxHeartBeatResp;
      })();
      mmbizwxadevremote.WARemoteDebug_DevHeartBeatReq = (function() {
        function WARemoteDebug_DevHeartBeatReq(properties) {
          if (properties) {
            for (var keys = Object.keys(properties), i = 0; i < keys.length; ++i)
              if (properties[keys[i]] != null)
                this[keys[i]] = properties[keys[i]];
          }
        }
        WARemoteDebug_DevHeartBeatReq.prototype.baseRequest = null;
        WARemoteDebug_DevHeartBeatReq.prototype.recvAck = 0;
        WARemoteDebug_DevHeartBeatReq.create = function create(properties) {
          return new WARemoteDebug_DevHeartBeatReq(properties);
        };
        WARemoteDebug_DevHeartBeatReq.encode = function encode(message, writer) {
          if (!writer)
            writer = $Writer.create();
          $root.mmbizwxadevremote.WARemoteDebug_BaseReq.encode(message.baseRequest, writer.uint32(
            /* id 1, wireType 2 =*/
            10
          ).fork()).ldelim();
          if (message.recvAck != null && message.hasOwnProperty("recvAck"))
            writer.uint32(
              /* id 2, wireType 0 =*/
              16
            ).uint32(message.recvAck);
          return writer;
        };
        WARemoteDebug_DevHeartBeatReq.encodeDelimited = function encodeDelimited(message, writer) {
          return this.encode(message, writer).ldelim();
        };
        WARemoteDebug_DevHeartBeatReq.decode = function decode(reader, length) {
          if (!(reader instanceof $Reader))
            reader = $Reader.create(reader);
          var end = length === void 0 ? reader.len : reader.pos + length, message = new $root.mmbizwxadevremote.WARemoteDebug_DevHeartBeatReq();
          while (reader.pos < end) {
            var tag = reader.uint32();
            switch (tag >>> 3) {
              case 1:
                message.baseRequest = $root.mmbizwxadevremote.WARemoteDebug_BaseReq.decode(reader, reader.uint32());
                break;
              case 2:
                message.recvAck = reader.uint32();
                break;
              default:
                reader.skipType(tag & 7);
                break;
            }
          }
          if (!message.hasOwnProperty("baseRequest"))
            throw $util.ProtocolError("missing required 'baseRequest'", {
              instance: message
            });
          return message;
        };
        WARemoteDebug_DevHeartBeatReq.decodeDelimited = function decodeDelimited(reader) {
          if (!(reader instanceof $Reader))
            reader = new $Reader(reader);
          return this.decode(reader, reader.uint32());
        };
        WARemoteDebug_DevHeartBeatReq.verify = function verify(message) {
          if (typeof message !== "object" || message === null)
            return "object expected";
          var error = $root.mmbizwxadevremote.WARemoteDebug_BaseReq.verify(message.baseRequest);
          if (error)
            return "baseRequest." + error;
          if (message.recvAck != null && message.hasOwnProperty("recvAck")) {
            if (!$util.isInteger(message.recvAck))
              return "recvAck: integer expected";
          }
          return null;
        };
        WARemoteDebug_DevHeartBeatReq.fromObject = function fromObject(object) {
          if (object instanceof $root.mmbizwxadevremote.WARemoteDebug_DevHeartBeatReq)
            return object;
          var message = new $root.mmbizwxadevremote.WARemoteDebug_DevHeartBeatReq();
          if (object.baseRequest != null) {
            if (typeof object.baseRequest !== "object")
              throw TypeError(".mmbizwxadevremote.WARemoteDebug_DevHeartBeatReq.baseRequest: object expected");
            message.baseRequest = $root.mmbizwxadevremote.WARemoteDebug_BaseReq.fromObject(object.baseRequest);
          }
          if (object.recvAck != null)
            message.recvAck = object.recvAck >>> 0;
          return message;
        };
        WARemoteDebug_DevHeartBeatReq.toObject = function toObject(message, options) {
          if (!options)
            options = {};
          var object = {};
          if (options.defaults) {
            object.baseRequest = null;
            object.recvAck = 0;
          }
          if (message.baseRequest != null && message.hasOwnProperty("baseRequest"))
            object.baseRequest = $root.mmbizwxadevremote.WARemoteDebug_BaseReq.toObject(message.baseRequest, options);
          if (message.recvAck != null && message.hasOwnProperty("recvAck"))
            object.recvAck = message.recvAck;
          return object;
        };
        WARemoteDebug_DevHeartBeatReq.prototype.toJSON = function toJSON() {
          return this.constructor.toObject(this, $protobuf.util.toJSONOptions);
        };
        return WARemoteDebug_DevHeartBeatReq;
      })();
      mmbizwxadevremote.WARemoteDebug_DevHeartBeatResp = (function() {
        function WARemoteDebug_DevHeartBeatResp(properties) {
          if (properties) {
            for (var keys = Object.keys(properties), i = 0; i < keys.length; ++i)
              if (properties[keys[i]] != null)
                this[keys[i]] = properties[keys[i]];
          }
        }
        WARemoteDebug_DevHeartBeatResp.prototype.baseResponse = null;
        WARemoteDebug_DevHeartBeatResp.create = function create(properties) {
          return new WARemoteDebug_DevHeartBeatResp(properties);
        };
        WARemoteDebug_DevHeartBeatResp.encode = function encode(message, writer) {
          if (!writer)
            writer = $Writer.create();
          $root.mmbizwxadevremote.WARemoteDebug_BaseResp.encode(message.baseResponse, writer.uint32(
            /* id 1, wireType 2 =*/
            10
          ).fork()).ldelim();
          return writer;
        };
        WARemoteDebug_DevHeartBeatResp.encodeDelimited = function encodeDelimited(message, writer) {
          return this.encode(message, writer).ldelim();
        };
        WARemoteDebug_DevHeartBeatResp.decode = function decode(reader, length) {
          if (!(reader instanceof $Reader))
            reader = $Reader.create(reader);
          var end = length === void 0 ? reader.len : reader.pos + length, message = new $root.mmbizwxadevremote.WARemoteDebug_DevHeartBeatResp();
          while (reader.pos < end) {
            var tag = reader.uint32();
            switch (tag >>> 3) {
              case 1:
                message.baseResponse = $root.mmbizwxadevremote.WARemoteDebug_BaseResp.decode(reader, reader.uint32());
                break;
              default:
                reader.skipType(tag & 7);
                break;
            }
          }
          if (!message.hasOwnProperty("baseResponse"))
            throw $util.ProtocolError("missing required 'baseResponse'", {
              instance: message
            });
          return message;
        };
        WARemoteDebug_DevHeartBeatResp.decodeDelimited = function decodeDelimited(reader) {
          if (!(reader instanceof $Reader))
            reader = new $Reader(reader);
          return this.decode(reader, reader.uint32());
        };
        WARemoteDebug_DevHeartBeatResp.verify = function verify(message) {
          if (typeof message !== "object" || message === null)
            return "object expected";
          var error = $root.mmbizwxadevremote.WARemoteDebug_BaseResp.verify(message.baseResponse);
          if (error)
            return "baseResponse." + error;
          return null;
        };
        WARemoteDebug_DevHeartBeatResp.fromObject = function fromObject(object) {
          if (object instanceof $root.mmbizwxadevremote.WARemoteDebug_DevHeartBeatResp)
            return object;
          var message = new $root.mmbizwxadevremote.WARemoteDebug_DevHeartBeatResp();
          if (object.baseResponse != null) {
            if (typeof object.baseResponse !== "object")
              throw TypeError(".mmbizwxadevremote.WARemoteDebug_DevHeartBeatResp.baseResponse: object expected");
            message.baseResponse = $root.mmbizwxadevremote.WARemoteDebug_BaseResp.fromObject(object.baseResponse);
          }
          return message;
        };
        WARemoteDebug_DevHeartBeatResp.toObject = function toObject(message, options) {
          if (!options)
            options = {};
          var object = {};
          if (options.defaults)
            object.baseResponse = null;
          if (message.baseResponse != null && message.hasOwnProperty("baseResponse"))
            object.baseResponse = $root.mmbizwxadevremote.WARemoteDebug_BaseResp.toObject(message.baseResponse, options);
          return object;
        };
        WARemoteDebug_DevHeartBeatResp.prototype.toJSON = function toJSON() {
          return this.constructor.toObject(this, $protobuf.util.toJSONOptions);
        };
        return WARemoteDebug_DevHeartBeatResp;
      })();
      mmbizwxadevremote.WARemoteDebug_RoomInfo = (function() {
        function WARemoteDebug_RoomInfo(properties) {
          if (properties) {
            for (var keys = Object.keys(properties), i = 0; i < keys.length; ++i)
              if (properties[keys[i]] != null)
                this[keys[i]] = properties[keys[i]];
          }
        }
        WARemoteDebug_RoomInfo.prototype.joinRoom = false;
        WARemoteDebug_RoomInfo.prototype.roomId = "";
        WARemoteDebug_RoomInfo.prototype.originalMd5 = "";
        WARemoteDebug_RoomInfo.prototype.roomStatus = 0;
        WARemoteDebug_RoomInfo.prototype.wxConnStatus = 0;
        WARemoteDebug_RoomInfo.prototype.devConnStatus = 0;
        WARemoteDebug_RoomInfo.create = function create(properties) {
          return new WARemoteDebug_RoomInfo(properties);
        };
        WARemoteDebug_RoomInfo.encode = function encode(message, writer) {
          if (!writer)
            writer = $Writer.create();
          if (message.joinRoom != null && message.hasOwnProperty("joinRoom"))
            writer.uint32(
              /* id 1, wireType 0 =*/
              8
            ).bool(message.joinRoom);
          if (message.roomId != null && message.hasOwnProperty("roomId"))
            writer.uint32(
              /* id 2, wireType 2 =*/
              18
            ).string(message.roomId);
          if (message.originalMd5 != null && message.hasOwnProperty("originalMd5"))
            writer.uint32(
              /* id 3, wireType 2 =*/
              26
            ).string(message.originalMd5);
          if (message.roomStatus != null && message.hasOwnProperty("roomStatus"))
            writer.uint32(
              /* id 4, wireType 0 =*/
              32
            ).uint32(message.roomStatus);
          if (message.wxConnStatus != null && message.hasOwnProperty("wxConnStatus"))
            writer.uint32(
              /* id 5, wireType 0 =*/
              40
            ).uint32(message.wxConnStatus);
          if (message.devConnStatus != null && message.hasOwnProperty("devConnStatus"))
            writer.uint32(
              /* id 6, wireType 0 =*/
              48
            ).uint32(message.devConnStatus);
          return writer;
        };
        WARemoteDebug_RoomInfo.encodeDelimited = function encodeDelimited(message, writer) {
          return this.encode(message, writer).ldelim();
        };
        WARemoteDebug_RoomInfo.decode = function decode(reader, length) {
          if (!(reader instanceof $Reader))
            reader = $Reader.create(reader);
          var end = length === void 0 ? reader.len : reader.pos + length, message = new $root.mmbizwxadevremote.WARemoteDebug_RoomInfo();
          while (reader.pos < end) {
            var tag = reader.uint32();
            switch (tag >>> 3) {
              case 1:
                message.joinRoom = reader.bool();
                break;
              case 2:
                message.roomId = reader.string();
                break;
              case 3:
                message.originalMd5 = reader.string();
                break;
              case 4:
                message.roomStatus = reader.uint32();
                break;
              case 5:
                message.wxConnStatus = reader.uint32();
                break;
              case 6:
                message.devConnStatus = reader.uint32();
                break;
              default:
                reader.skipType(tag & 7);
                break;
            }
          }
          return message;
        };
        WARemoteDebug_RoomInfo.decodeDelimited = function decodeDelimited(reader) {
          if (!(reader instanceof $Reader))
            reader = new $Reader(reader);
          return this.decode(reader, reader.uint32());
        };
        WARemoteDebug_RoomInfo.verify = function verify(message) {
          if (typeof message !== "object" || message === null)
            return "object expected";
          if (message.joinRoom != null && message.hasOwnProperty("joinRoom")) {
            if (typeof message.joinRoom !== "boolean")
              return "joinRoom: boolean expected";
          }
          if (message.roomId != null && message.hasOwnProperty("roomId")) {
            if (!$util.isString(message.roomId))
              return "roomId: string expected";
          }
          if (message.originalMd5 != null && message.hasOwnProperty("originalMd5")) {
            if (!$util.isString(message.originalMd5))
              return "originalMd5: string expected";
          }
          if (message.roomStatus != null && message.hasOwnProperty("roomStatus")) {
            if (!$util.isInteger(message.roomStatus))
              return "roomStatus: integer expected";
          }
          if (message.wxConnStatus != null && message.hasOwnProperty("wxConnStatus")) {
            if (!$util.isInteger(message.wxConnStatus))
              return "wxConnStatus: integer expected";
          }
          if (message.devConnStatus != null && message.hasOwnProperty("devConnStatus")) {
            if (!$util.isInteger(message.devConnStatus))
              return "devConnStatus: integer expected";
          }
          return null;
        };
        WARemoteDebug_RoomInfo.fromObject = function fromObject(object) {
          if (object instanceof $root.mmbizwxadevremote.WARemoteDebug_RoomInfo)
            return object;
          var message = new $root.mmbizwxadevremote.WARemoteDebug_RoomInfo();
          if (object.joinRoom != null)
            message.joinRoom = Boolean(object.joinRoom);
          if (object.roomId != null)
            message.roomId = String(object.roomId);
          if (object.originalMd5 != null)
            message.originalMd5 = String(object.originalMd5);
          if (object.roomStatus != null)
            message.roomStatus = object.roomStatus >>> 0;
          if (object.wxConnStatus != null)
            message.wxConnStatus = object.wxConnStatus >>> 0;
          if (object.devConnStatus != null)
            message.devConnStatus = object.devConnStatus >>> 0;
          return message;
        };
        WARemoteDebug_RoomInfo.toObject = function toObject(message, options) {
          if (!options)
            options = {};
          var object = {};
          if (options.defaults) {
            object.joinRoom = false;
            object.roomId = "";
            object.originalMd5 = "";
            object.roomStatus = 0;
            object.wxConnStatus = 0;
            object.devConnStatus = 0;
          }
          if (message.joinRoom != null && message.hasOwnProperty("joinRoom"))
            object.joinRoom = message.joinRoom;
          if (message.roomId != null && message.hasOwnProperty("roomId"))
            object.roomId = message.roomId;
          if (message.originalMd5 != null && message.hasOwnProperty("originalMd5"))
            object.originalMd5 = message.originalMd5;
          if (message.roomStatus != null && message.hasOwnProperty("roomStatus"))
            object.roomStatus = message.roomStatus;
          if (message.wxConnStatus != null && message.hasOwnProperty("wxConnStatus"))
            object.wxConnStatus = message.wxConnStatus;
          if (message.devConnStatus != null && message.hasOwnProperty("devConnStatus"))
            object.devConnStatus = message.devConnStatus;
          return object;
        };
        WARemoteDebug_RoomInfo.prototype.toJSON = function toJSON() {
          return this.constructor.toObject(this, $protobuf.util.toJSONOptions);
        };
        return WARemoteDebug_RoomInfo;
      })();
      mmbizwxadevremote.WARemoteDebug_WxLoginReq = (function() {
        function WARemoteDebug_WxLoginReq(properties) {
          if (properties) {
            for (var keys = Object.keys(properties), i = 0; i < keys.length; ++i)
              if (properties[keys[i]] != null)
                this[keys[i]] = properties[keys[i]];
          }
        }
        WARemoteDebug_WxLoginReq.prototype.baseRequest = null;
        WARemoteDebug_WxLoginReq.prototype.loginTicket = "";
        WARemoteDebug_WxLoginReq.create = function create(properties) {
          return new WARemoteDebug_WxLoginReq(properties);
        };
        WARemoteDebug_WxLoginReq.encode = function encode(message, writer) {
          if (!writer)
            writer = $Writer.create();
          $root.mmbizwxadevremote.WARemoteDebug_BaseReq.encode(message.baseRequest, writer.uint32(
            /* id 1, wireType 2 =*/
            10
          ).fork()).ldelim();
          if (message.loginTicket != null && message.hasOwnProperty("loginTicket"))
            writer.uint32(
              /* id 2, wireType 2 =*/
              18
            ).string(message.loginTicket);
          return writer;
        };
        WARemoteDebug_WxLoginReq.encodeDelimited = function encodeDelimited(message, writer) {
          return this.encode(message, writer).ldelim();
        };
        WARemoteDebug_WxLoginReq.decode = function decode(reader, length) {
          if (!(reader instanceof $Reader))
            reader = $Reader.create(reader);
          var end = length === void 0 ? reader.len : reader.pos + length, message = new $root.mmbizwxadevremote.WARemoteDebug_WxLoginReq();
          while (reader.pos < end) {
            var tag = reader.uint32();
            switch (tag >>> 3) {
              case 1:
                message.baseRequest = $root.mmbizwxadevremote.WARemoteDebug_BaseReq.decode(reader, reader.uint32());
                break;
              case 2:
                message.loginTicket = reader.string();
                break;
              default:
                reader.skipType(tag & 7);
                break;
            }
          }
          if (!message.hasOwnProperty("baseRequest"))
            throw $util.ProtocolError("missing required 'baseRequest'", {
              instance: message
            });
          return message;
        };
        WARemoteDebug_WxLoginReq.decodeDelimited = function decodeDelimited(reader) {
          if (!(reader instanceof $Reader))
            reader = new $Reader(reader);
          return this.decode(reader, reader.uint32());
        };
        WARemoteDebug_WxLoginReq.verify = function verify(message) {
          if (typeof message !== "object" || message === null)
            return "object expected";
          var error = $root.mmbizwxadevremote.WARemoteDebug_BaseReq.verify(message.baseRequest);
          if (error)
            return "baseRequest." + error;
          if (message.loginTicket != null && message.hasOwnProperty("loginTicket")) {
            if (!$util.isString(message.loginTicket))
              return "loginTicket: string expected";
          }
          return null;
        };
        WARemoteDebug_WxLoginReq.fromObject = function fromObject(object) {
          if (object instanceof $root.mmbizwxadevremote.WARemoteDebug_WxLoginReq)
            return object;
          var message = new $root.mmbizwxadevremote.WARemoteDebug_WxLoginReq();
          if (object.baseRequest != null) {
            if (typeof object.baseRequest !== "object")
              throw TypeError(".mmbizwxadevremote.WARemoteDebug_WxLoginReq.baseRequest: object expected");
            message.baseRequest = $root.mmbizwxadevremote.WARemoteDebug_BaseReq.fromObject(object.baseRequest);
          }
          if (object.loginTicket != null)
            message.loginTicket = String(object.loginTicket);
          return message;
        };
        WARemoteDebug_WxLoginReq.toObject = function toObject(message, options) {
          if (!options)
            options = {};
          var object = {};
          if (options.defaults) {
            object.baseRequest = null;
            object.loginTicket = "";
          }
          if (message.baseRequest != null && message.hasOwnProperty("baseRequest"))
            object.baseRequest = $root.mmbizwxadevremote.WARemoteDebug_BaseReq.toObject(message.baseRequest, options);
          if (message.loginTicket != null && message.hasOwnProperty("loginTicket"))
            object.loginTicket = message.loginTicket;
          return object;
        };
        WARemoteDebug_WxLoginReq.prototype.toJSON = function toJSON() {
          return this.constructor.toObject(this, $protobuf.util.toJSONOptions);
        };
        return WARemoteDebug_WxLoginReq;
      })();
      mmbizwxadevremote.WARemoteDebug_WxLoginResp = (function() {
        function WARemoteDebug_WxLoginResp(properties) {
          if (properties) {
            for (var keys = Object.keys(properties), i = 0; i < keys.length; ++i)
              if (properties[keys[i]] != null)
                this[keys[i]] = properties[keys[i]];
          }
        }
        WARemoteDebug_WxLoginResp.prototype.baseResponse = null;
        WARemoteDebug_WxLoginResp.prototype.roomInfo = null;
        WARemoteDebug_WxLoginResp.create = function create(properties) {
          return new WARemoteDebug_WxLoginResp(properties);
        };
        WARemoteDebug_WxLoginResp.encode = function encode(message, writer) {
          if (!writer)
            writer = $Writer.create();
          $root.mmbizwxadevremote.WARemoteDebug_BaseResp.encode(message.baseResponse, writer.uint32(
            /* id 1, wireType 2 =*/
            10
          ).fork()).ldelim();
          if (message.roomInfo != null && message.hasOwnProperty("roomInfo"))
            $root.mmbizwxadevremote.WARemoteDebug_RoomInfo.encode(message.roomInfo, writer.uint32(
              /* id 2, wireType 2 =*/
              18
            ).fork()).ldelim();
          return writer;
        };
        WARemoteDebug_WxLoginResp.encodeDelimited = function encodeDelimited(message, writer) {
          return this.encode(message, writer).ldelim();
        };
        WARemoteDebug_WxLoginResp.decode = function decode(reader, length) {
          if (!(reader instanceof $Reader))
            reader = $Reader.create(reader);
          var end = length === void 0 ? reader.len : reader.pos + length, message = new $root.mmbizwxadevremote.WARemoteDebug_WxLoginResp();
          while (reader.pos < end) {
            var tag = reader.uint32();
            switch (tag >>> 3) {
              case 1:
                message.baseResponse = $root.mmbizwxadevremote.WARemoteDebug_BaseResp.decode(reader, reader.uint32());
                break;
              case 2:
                message.roomInfo = $root.mmbizwxadevremote.WARemoteDebug_RoomInfo.decode(reader, reader.uint32());
                break;
              default:
                reader.skipType(tag & 7);
                break;
            }
          }
          if (!message.hasOwnProperty("baseResponse"))
            throw $util.ProtocolError("missing required 'baseResponse'", {
              instance: message
            });
          return message;
        };
        WARemoteDebug_WxLoginResp.decodeDelimited = function decodeDelimited(reader) {
          if (!(reader instanceof $Reader))
            reader = new $Reader(reader);
          return this.decode(reader, reader.uint32());
        };
        WARemoteDebug_WxLoginResp.verify = function verify(message) {
          if (typeof message !== "object" || message === null)
            return "object expected";
          var error = $root.mmbizwxadevremote.WARemoteDebug_BaseResp.verify(message.baseResponse);
          if (error)
            return "baseResponse." + error;
          if (message.roomInfo != null && message.hasOwnProperty("roomInfo")) {
            error = $root.mmbizwxadevremote.WARemoteDebug_RoomInfo.verify(message.roomInfo);
            if (error)
              return "roomInfo." + error;
          }
          return null;
        };
        WARemoteDebug_WxLoginResp.fromObject = function fromObject(object) {
          if (object instanceof $root.mmbizwxadevremote.WARemoteDebug_WxLoginResp)
            return object;
          var message = new $root.mmbizwxadevremote.WARemoteDebug_WxLoginResp();
          if (object.baseResponse != null) {
            if (typeof object.baseResponse !== "object")
              throw TypeError(".mmbizwxadevremote.WARemoteDebug_WxLoginResp.baseResponse: object expected");
            message.baseResponse = $root.mmbizwxadevremote.WARemoteDebug_BaseResp.fromObject(object.baseResponse);
          }
          if (object.roomInfo != null) {
            if (typeof object.roomInfo !== "object")
              throw TypeError(".mmbizwxadevremote.WARemoteDebug_WxLoginResp.roomInfo: object expected");
            message.roomInfo = $root.mmbizwxadevremote.WARemoteDebug_RoomInfo.fromObject(object.roomInfo);
          }
          return message;
        };
        WARemoteDebug_WxLoginResp.toObject = function toObject(message, options) {
          if (!options)
            options = {};
          var object = {};
          if (options.defaults) {
            object.baseResponse = null;
            object.roomInfo = null;
          }
          if (message.baseResponse != null && message.hasOwnProperty("baseResponse"))
            object.baseResponse = $root.mmbizwxadevremote.WARemoteDebug_BaseResp.toObject(message.baseResponse, options);
          if (message.roomInfo != null && message.hasOwnProperty("roomInfo"))
            object.roomInfo = $root.mmbizwxadevremote.WARemoteDebug_RoomInfo.toObject(message.roomInfo, options);
          return object;
        };
        WARemoteDebug_WxLoginResp.prototype.toJSON = function toJSON() {
          return this.constructor.toObject(this, $protobuf.util.toJSONOptions);
        };
        return WARemoteDebug_WxLoginResp;
      })();
      mmbizwxadevremote.WARemoteDebug_DevLoginReq = (function() {
        function WARemoteDebug_DevLoginReq(properties) {
          if (properties) {
            for (var keys = Object.keys(properties), i = 0; i < keys.length; ++i)
              if (properties[keys[i]] != null)
                this[keys[i]] = properties[keys[i]];
          }
        }
        WARemoteDebug_DevLoginReq.prototype.baseRequest = null;
        WARemoteDebug_DevLoginReq.prototype.newticket = "";
        WARemoteDebug_DevLoginReq.prototype.autodev = 0;
        WARemoteDebug_DevLoginReq.create = function create(properties) {
          return new WARemoteDebug_DevLoginReq(properties);
        };
        WARemoteDebug_DevLoginReq.encode = function encode(message, writer) {
          if (!writer)
            writer = $Writer.create();
          $root.mmbizwxadevremote.WARemoteDebug_BaseReq.encode(message.baseRequest, writer.uint32(
            /* id 1, wireType 2 =*/
            10
          ).fork()).ldelim();
          if (message.newticket != null && message.hasOwnProperty("newticket"))
            writer.uint32(
              /* id 2, wireType 2 =*/
              18
            ).string(message.newticket);
          if (message.autodev != null && message.hasOwnProperty("autodev"))
            writer.uint32(
              /* id 3, wireType 0 =*/
              24
            ).uint32(message.autodev);
          return writer;
        };
        WARemoteDebug_DevLoginReq.encodeDelimited = function encodeDelimited(message, writer) {
          return this.encode(message, writer).ldelim();
        };
        WARemoteDebug_DevLoginReq.decode = function decode(reader, length) {
          if (!(reader instanceof $Reader))
            reader = $Reader.create(reader);
          var end = length === void 0 ? reader.len : reader.pos + length, message = new $root.mmbizwxadevremote.WARemoteDebug_DevLoginReq();
          while (reader.pos < end) {
            var tag = reader.uint32();
            switch (tag >>> 3) {
              case 1:
                message.baseRequest = $root.mmbizwxadevremote.WARemoteDebug_BaseReq.decode(reader, reader.uint32());
                break;
              case 2:
                message.newticket = reader.string();
                break;
              case 3:
                message.autodev = reader.uint32();
                break;
              default:
                reader.skipType(tag & 7);
                break;
            }
          }
          if (!message.hasOwnProperty("baseRequest"))
            throw $util.ProtocolError("missing required 'baseRequest'", {
              instance: message
            });
          return message;
        };
        WARemoteDebug_DevLoginReq.decodeDelimited = function decodeDelimited(reader) {
          if (!(reader instanceof $Reader))
            reader = new $Reader(reader);
          return this.decode(reader, reader.uint32());
        };
        WARemoteDebug_DevLoginReq.verify = function verify(message) {
          if (typeof message !== "object" || message === null)
            return "object expected";
          var error = $root.mmbizwxadevremote.WARemoteDebug_BaseReq.verify(message.baseRequest);
          if (error)
            return "baseRequest." + error;
          if (message.newticket != null && message.hasOwnProperty("newticket")) {
            if (!$util.isString(message.newticket))
              return "newticket: string expected";
          }
          if (message.autodev != null && message.hasOwnProperty("autodev")) {
            if (!$util.isInteger(message.autodev))
              return "autodev: integer expected";
          }
          return null;
        };
        WARemoteDebug_DevLoginReq.fromObject = function fromObject(object) {
          if (object instanceof $root.mmbizwxadevremote.WARemoteDebug_DevLoginReq)
            return object;
          var message = new $root.mmbizwxadevremote.WARemoteDebug_DevLoginReq();
          if (object.baseRequest != null) {
            if (typeof object.baseRequest !== "object")
              throw TypeError(".mmbizwxadevremote.WARemoteDebug_DevLoginReq.baseRequest: object expected");
            message.baseRequest = $root.mmbizwxadevremote.WARemoteDebug_BaseReq.fromObject(object.baseRequest);
          }
          if (object.newticket != null)
            message.newticket = String(object.newticket);
          if (object.autodev != null)
            message.autodev = object.autodev >>> 0;
          return message;
        };
        WARemoteDebug_DevLoginReq.toObject = function toObject(message, options) {
          if (!options)
            options = {};
          var object = {};
          if (options.defaults) {
            object.baseRequest = null;
            object.newticket = "";
            object.autodev = 0;
          }
          if (message.baseRequest != null && message.hasOwnProperty("baseRequest"))
            object.baseRequest = $root.mmbizwxadevremote.WARemoteDebug_BaseReq.toObject(message.baseRequest, options);
          if (message.newticket != null && message.hasOwnProperty("newticket"))
            object.newticket = message.newticket;
          if (message.autodev != null && message.hasOwnProperty("autodev"))
            object.autodev = message.autodev;
          return object;
        };
        WARemoteDebug_DevLoginReq.prototype.toJSON = function toJSON() {
          return this.constructor.toObject(this, $protobuf.util.toJSONOptions);
        };
        return WARemoteDebug_DevLoginReq;
      })();
      mmbizwxadevremote.WARemoteDebug_DevLoginResp = (function() {
        function WARemoteDebug_DevLoginResp(properties) {
          if (properties) {
            for (var keys = Object.keys(properties), i = 0; i < keys.length; ++i)
              if (properties[keys[i]] != null)
                this[keys[i]] = properties[keys[i]];
          }
        }
        WARemoteDebug_DevLoginResp.prototype.baseResponse = null;
        WARemoteDebug_DevLoginResp.prototype.roomInfo = null;
        WARemoteDebug_DevLoginResp.create = function create(properties) {
          return new WARemoteDebug_DevLoginResp(properties);
        };
        WARemoteDebug_DevLoginResp.encode = function encode(message, writer) {
          if (!writer)
            writer = $Writer.create();
          $root.mmbizwxadevremote.WARemoteDebug_BaseResp.encode(message.baseResponse, writer.uint32(
            /* id 1, wireType 2 =*/
            10
          ).fork()).ldelim();
          if (message.roomInfo != null && message.hasOwnProperty("roomInfo"))
            $root.mmbizwxadevremote.WARemoteDebug_RoomInfo.encode(message.roomInfo, writer.uint32(
              /* id 2, wireType 2 =*/
              18
            ).fork()).ldelim();
          return writer;
        };
        WARemoteDebug_DevLoginResp.encodeDelimited = function encodeDelimited(message, writer) {
          return this.encode(message, writer).ldelim();
        };
        WARemoteDebug_DevLoginResp.decode = function decode(reader, length) {
          if (!(reader instanceof $Reader))
            reader = $Reader.create(reader);
          var end = length === void 0 ? reader.len : reader.pos + length, message = new $root.mmbizwxadevremote.WARemoteDebug_DevLoginResp();
          while (reader.pos < end) {
            var tag = reader.uint32();
            switch (tag >>> 3) {
              case 1:
                message.baseResponse = $root.mmbizwxadevremote.WARemoteDebug_BaseResp.decode(reader, reader.uint32());
                break;
              case 2:
                message.roomInfo = $root.mmbizwxadevremote.WARemoteDebug_RoomInfo.decode(reader, reader.uint32());
                break;
              default:
                reader.skipType(tag & 7);
                break;
            }
          }
          if (!message.hasOwnProperty("baseResponse"))
            throw $util.ProtocolError("missing required 'baseResponse'", {
              instance: message
            });
          return message;
        };
        WARemoteDebug_DevLoginResp.decodeDelimited = function decodeDelimited(reader) {
          if (!(reader instanceof $Reader))
            reader = new $Reader(reader);
          return this.decode(reader, reader.uint32());
        };
        WARemoteDebug_DevLoginResp.verify = function verify(message) {
          if (typeof message !== "object" || message === null)
            return "object expected";
          var error = $root.mmbizwxadevremote.WARemoteDebug_BaseResp.verify(message.baseResponse);
          if (error)
            return "baseResponse." + error;
          if (message.roomInfo != null && message.hasOwnProperty("roomInfo")) {
            error = $root.mmbizwxadevremote.WARemoteDebug_RoomInfo.verify(message.roomInfo);
            if (error)
              return "roomInfo." + error;
          }
          return null;
        };
        WARemoteDebug_DevLoginResp.fromObject = function fromObject(object) {
          if (object instanceof $root.mmbizwxadevremote.WARemoteDebug_DevLoginResp)
            return object;
          var message = new $root.mmbizwxadevremote.WARemoteDebug_DevLoginResp();
          if (object.baseResponse != null) {
            if (typeof object.baseResponse !== "object")
              throw TypeError(".mmbizwxadevremote.WARemoteDebug_DevLoginResp.baseResponse: object expected");
            message.baseResponse = $root.mmbizwxadevremote.WARemoteDebug_BaseResp.fromObject(object.baseResponse);
          }
          if (object.roomInfo != null) {
            if (typeof object.roomInfo !== "object")
              throw TypeError(".mmbizwxadevremote.WARemoteDebug_DevLoginResp.roomInfo: object expected");
            message.roomInfo = $root.mmbizwxadevremote.WARemoteDebug_RoomInfo.fromObject(object.roomInfo);
          }
          return message;
        };
        WARemoteDebug_DevLoginResp.toObject = function toObject(message, options) {
          if (!options)
            options = {};
          var object = {};
          if (options.defaults) {
            object.baseResponse = null;
            object.roomInfo = null;
          }
          if (message.baseResponse != null && message.hasOwnProperty("baseResponse"))
            object.baseResponse = $root.mmbizwxadevremote.WARemoteDebug_BaseResp.toObject(message.baseResponse, options);
          if (message.roomInfo != null && message.hasOwnProperty("roomInfo"))
            object.roomInfo = $root.mmbizwxadevremote.WARemoteDebug_RoomInfo.toObject(message.roomInfo, options);
          return object;
        };
        WARemoteDebug_DevLoginResp.prototype.toJSON = function toJSON() {
          return this.constructor.toObject(this, $protobuf.util.toJSONOptions);
        };
        return WARemoteDebug_DevLoginResp;
      })();
      mmbizwxadevremote.WARemoteDebug_WxJoinRoomReq = (function() {
        function WARemoteDebug_WxJoinRoomReq(properties) {
          if (properties) {
            for (var keys = Object.keys(properties), i = 0; i < keys.length; ++i)
              if (properties[keys[i]] != null)
                this[keys[i]] = properties[keys[i]];
          }
        }
        WARemoteDebug_WxJoinRoomReq.prototype.baseRequest = null;
        WARemoteDebug_WxJoinRoomReq.prototype.username = "";
        WARemoteDebug_WxJoinRoomReq.prototype.roomId = "";
        WARemoteDebug_WxJoinRoomReq.prototype.wxpkgInfo = "";
        WARemoteDebug_WxJoinRoomReq.create = function create(properties) {
          return new WARemoteDebug_WxJoinRoomReq(properties);
        };
        WARemoteDebug_WxJoinRoomReq.encode = function encode(message, writer) {
          if (!writer)
            writer = $Writer.create();
          $root.mmbizwxadevremote.WARemoteDebug_BaseReq.encode(message.baseRequest, writer.uint32(
            /* id 1, wireType 2 =*/
            10
          ).fork()).ldelim();
          if (message.username != null && message.hasOwnProperty("username"))
            writer.uint32(
              /* id 2, wireType 2 =*/
              18
            ).string(message.username);
          if (message.roomId != null && message.hasOwnProperty("roomId"))
            writer.uint32(
              /* id 3, wireType 2 =*/
              26
            ).string(message.roomId);
          if (message.wxpkgInfo != null && message.hasOwnProperty("wxpkgInfo"))
            writer.uint32(
              /* id 4, wireType 2 =*/
              34
            ).string(message.wxpkgInfo);
          return writer;
        };
        WARemoteDebug_WxJoinRoomReq.encodeDelimited = function encodeDelimited(message, writer) {
          return this.encode(message, writer).ldelim();
        };
        WARemoteDebug_WxJoinRoomReq.decode = function decode(reader, length) {
          if (!(reader instanceof $Reader))
            reader = $Reader.create(reader);
          var end = length === void 0 ? reader.len : reader.pos + length, message = new $root.mmbizwxadevremote.WARemoteDebug_WxJoinRoomReq();
          while (reader.pos < end) {
            var tag = reader.uint32();
            switch (tag >>> 3) {
              case 1:
                message.baseRequest = $root.mmbizwxadevremote.WARemoteDebug_BaseReq.decode(reader, reader.uint32());
                break;
              case 2:
                message.username = reader.string();
                break;
              case 3:
                message.roomId = reader.string();
                break;
              case 4:
                message.wxpkgInfo = reader.string();
                break;
              default:
                reader.skipType(tag & 7);
                break;
            }
          }
          if (!message.hasOwnProperty("baseRequest"))
            throw $util.ProtocolError("missing required 'baseRequest'", {
              instance: message
            });
          return message;
        };
        WARemoteDebug_WxJoinRoomReq.decodeDelimited = function decodeDelimited(reader) {
          if (!(reader instanceof $Reader))
            reader = new $Reader(reader);
          return this.decode(reader, reader.uint32());
        };
        WARemoteDebug_WxJoinRoomReq.verify = function verify(message) {
          if (typeof message !== "object" || message === null)
            return "object expected";
          var error = $root.mmbizwxadevremote.WARemoteDebug_BaseReq.verify(message.baseRequest);
          if (error)
            return "baseRequest." + error;
          if (message.username != null && message.hasOwnProperty("username")) {
            if (!$util.isString(message.username))
              return "username: string expected";
          }
          if (message.roomId != null && message.hasOwnProperty("roomId")) {
            if (!$util.isString(message.roomId))
              return "roomId: string expected";
          }
          if (message.wxpkgInfo != null && message.hasOwnProperty("wxpkgInfo")) {
            if (!$util.isString(message.wxpkgInfo))
              return "wxpkgInfo: string expected";
          }
          return null;
        };
        WARemoteDebug_WxJoinRoomReq.fromObject = function fromObject(object) {
          if (object instanceof $root.mmbizwxadevremote.WARemoteDebug_WxJoinRoomReq)
            return object;
          var message = new $root.mmbizwxadevremote.WARemoteDebug_WxJoinRoomReq();
          if (object.baseRequest != null) {
            if (typeof object.baseRequest !== "object")
              throw TypeError(".mmbizwxadevremote.WARemoteDebug_WxJoinRoomReq.baseRequest: object expected");
            message.baseRequest = $root.mmbizwxadevremote.WARemoteDebug_BaseReq.fromObject(object.baseRequest);
          }
          if (object.username != null)
            message.username = String(object.username);
          if (object.roomId != null)
            message.roomId = String(object.roomId);
          if (object.wxpkgInfo != null)
            message.wxpkgInfo = String(object.wxpkgInfo);
          return message;
        };
        WARemoteDebug_WxJoinRoomReq.toObject = function toObject(message, options) {
          if (!options)
            options = {};
          var object = {};
          if (options.defaults) {
            object.baseRequest = null;
            object.username = "";
            object.roomId = "";
            object.wxpkgInfo = "";
          }
          if (message.baseRequest != null && message.hasOwnProperty("baseRequest"))
            object.baseRequest = $root.mmbizwxadevremote.WARemoteDebug_BaseReq.toObject(message.baseRequest, options);
          if (message.username != null && message.hasOwnProperty("username"))
            object.username = message.username;
          if (message.roomId != null && message.hasOwnProperty("roomId"))
            object.roomId = message.roomId;
          if (message.wxpkgInfo != null && message.hasOwnProperty("wxpkgInfo"))
            object.wxpkgInfo = message.wxpkgInfo;
          return object;
        };
        WARemoteDebug_WxJoinRoomReq.prototype.toJSON = function toJSON() {
          return this.constructor.toObject(this, $protobuf.util.toJSONOptions);
        };
        return WARemoteDebug_WxJoinRoomReq;
      })();
      mmbizwxadevremote.WARemoteDebug_WxJoinRoomResp = (function() {
        function WARemoteDebug_WxJoinRoomResp(properties) {
          if (properties) {
            for (var keys = Object.keys(properties), i = 0; i < keys.length; ++i)
              if (properties[keys[i]] != null)
                this[keys[i]] = properties[keys[i]];
          }
        }
        WARemoteDebug_WxJoinRoomResp.prototype.baseResponse = null;
        WARemoteDebug_WxJoinRoomResp.create = function create(properties) {
          return new WARemoteDebug_WxJoinRoomResp(properties);
        };
        WARemoteDebug_WxJoinRoomResp.encode = function encode(message, writer) {
          if (!writer)
            writer = $Writer.create();
          $root.mmbizwxadevremote.WARemoteDebug_BaseResp.encode(message.baseResponse, writer.uint32(
            /* id 1, wireType 2 =*/
            10
          ).fork()).ldelim();
          return writer;
        };
        WARemoteDebug_WxJoinRoomResp.encodeDelimited = function encodeDelimited(message, writer) {
          return this.encode(message, writer).ldelim();
        };
        WARemoteDebug_WxJoinRoomResp.decode = function decode(reader, length) {
          if (!(reader instanceof $Reader))
            reader = $Reader.create(reader);
          var end = length === void 0 ? reader.len : reader.pos + length, message = new $root.mmbizwxadevremote.WARemoteDebug_WxJoinRoomResp();
          while (reader.pos < end) {
            var tag = reader.uint32();
            switch (tag >>> 3) {
              case 1:
                message.baseResponse = $root.mmbizwxadevremote.WARemoteDebug_BaseResp.decode(reader, reader.uint32());
                break;
              default:
                reader.skipType(tag & 7);
                break;
            }
          }
          if (!message.hasOwnProperty("baseResponse"))
            throw $util.ProtocolError("missing required 'baseResponse'", {
              instance: message
            });
          return message;
        };
        WARemoteDebug_WxJoinRoomResp.decodeDelimited = function decodeDelimited(reader) {
          if (!(reader instanceof $Reader))
            reader = new $Reader(reader);
          return this.decode(reader, reader.uint32());
        };
        WARemoteDebug_WxJoinRoomResp.verify = function verify(message) {
          if (typeof message !== "object" || message === null)
            return "object expected";
          var error = $root.mmbizwxadevremote.WARemoteDebug_BaseResp.verify(message.baseResponse);
          if (error)
            return "baseResponse." + error;
          return null;
        };
        WARemoteDebug_WxJoinRoomResp.fromObject = function fromObject(object) {
          if (object instanceof $root.mmbizwxadevremote.WARemoteDebug_WxJoinRoomResp)
            return object;
          var message = new $root.mmbizwxadevremote.WARemoteDebug_WxJoinRoomResp();
          if (object.baseResponse != null) {
            if (typeof object.baseResponse !== "object")
              throw TypeError(".mmbizwxadevremote.WARemoteDebug_WxJoinRoomResp.baseResponse: object expected");
            message.baseResponse = $root.mmbizwxadevremote.WARemoteDebug_BaseResp.fromObject(object.baseResponse);
          }
          return message;
        };
        WARemoteDebug_WxJoinRoomResp.toObject = function toObject(message, options) {
          if (!options)
            options = {};
          var object = {};
          if (options.defaults)
            object.baseResponse = null;
          if (message.baseResponse != null && message.hasOwnProperty("baseResponse"))
            object.baseResponse = $root.mmbizwxadevremote.WARemoteDebug_BaseResp.toObject(message.baseResponse, options);
          return object;
        };
        WARemoteDebug_WxJoinRoomResp.prototype.toJSON = function toJSON() {
          return this.constructor.toObject(this, $protobuf.util.toJSONOptions);
        };
        return WARemoteDebug_WxJoinRoomResp;
      })();
      mmbizwxadevremote.WARemoteDebug_DevJoinRoomReq = (function() {
        function WARemoteDebug_DevJoinRoomReq(properties) {
          if (properties) {
            for (var keys = Object.keys(properties), i = 0; i < keys.length; ++i)
              if (properties[keys[i]] != null)
                this[keys[i]] = properties[keys[i]];
          }
        }
        WARemoteDebug_DevJoinRoomReq.prototype.baseRequest = null;
        WARemoteDebug_DevJoinRoomReq.prototype.appid = "";
        WARemoteDebug_DevJoinRoomReq.prototype.roomId = "";
        WARemoteDebug_DevJoinRoomReq.prototype.wxpkgInfo = "";
        WARemoteDebug_DevJoinRoomReq.create = function create(properties) {
          return new WARemoteDebug_DevJoinRoomReq(properties);
        };
        WARemoteDebug_DevJoinRoomReq.encode = function encode(message, writer) {
          if (!writer)
            writer = $Writer.create();
          $root.mmbizwxadevremote.WARemoteDebug_BaseReq.encode(message.baseRequest, writer.uint32(
            /* id 1, wireType 2 =*/
            10
          ).fork()).ldelim();
          if (message.appid != null && message.hasOwnProperty("appid"))
            writer.uint32(
              /* id 2, wireType 2 =*/
              18
            ).string(message.appid);
          if (message.roomId != null && message.hasOwnProperty("roomId"))
            writer.uint32(
              /* id 3, wireType 2 =*/
              26
            ).string(message.roomId);
          if (message.wxpkgInfo != null && message.hasOwnProperty("wxpkgInfo"))
            writer.uint32(
              /* id 4, wireType 2 =*/
              34
            ).string(message.wxpkgInfo);
          return writer;
        };
        WARemoteDebug_DevJoinRoomReq.encodeDelimited = function encodeDelimited(message, writer) {
          return this.encode(message, writer).ldelim();
        };
        WARemoteDebug_DevJoinRoomReq.decode = function decode(reader, length) {
          if (!(reader instanceof $Reader))
            reader = $Reader.create(reader);
          var end = length === void 0 ? reader.len : reader.pos + length, message = new $root.mmbizwxadevremote.WARemoteDebug_DevJoinRoomReq();
          while (reader.pos < end) {
            var tag = reader.uint32();
            switch (tag >>> 3) {
              case 1:
                message.baseRequest = $root.mmbizwxadevremote.WARemoteDebug_BaseReq.decode(reader, reader.uint32());
                break;
              case 2:
                message.appid = reader.string();
                break;
              case 3:
                message.roomId = reader.string();
                break;
              case 4:
                message.wxpkgInfo = reader.string();
                break;
              default:
                reader.skipType(tag & 7);
                break;
            }
          }
          if (!message.hasOwnProperty("baseRequest"))
            throw $util.ProtocolError("missing required 'baseRequest'", {
              instance: message
            });
          return message;
        };
        WARemoteDebug_DevJoinRoomReq.decodeDelimited = function decodeDelimited(reader) {
          if (!(reader instanceof $Reader))
            reader = new $Reader(reader);
          return this.decode(reader, reader.uint32());
        };
        WARemoteDebug_DevJoinRoomReq.verify = function verify(message) {
          if (typeof message !== "object" || message === null)
            return "object expected";
          var error = $root.mmbizwxadevremote.WARemoteDebug_BaseReq.verify(message.baseRequest);
          if (error)
            return "baseRequest." + error;
          if (message.appid != null && message.hasOwnProperty("appid")) {
            if (!$util.isString(message.appid))
              return "appid: string expected";
          }
          if (message.roomId != null && message.hasOwnProperty("roomId")) {
            if (!$util.isString(message.roomId))
              return "roomId: string expected";
          }
          if (message.wxpkgInfo != null && message.hasOwnProperty("wxpkgInfo")) {
            if (!$util.isString(message.wxpkgInfo))
              return "wxpkgInfo: string expected";
          }
          return null;
        };
        WARemoteDebug_DevJoinRoomReq.fromObject = function fromObject(object) {
          if (object instanceof $root.mmbizwxadevremote.WARemoteDebug_DevJoinRoomReq)
            return object;
          var message = new $root.mmbizwxadevremote.WARemoteDebug_DevJoinRoomReq();
          if (object.baseRequest != null) {
            if (typeof object.baseRequest !== "object")
              throw TypeError(".mmbizwxadevremote.WARemoteDebug_DevJoinRoomReq.baseRequest: object expected");
            message.baseRequest = $root.mmbizwxadevremote.WARemoteDebug_BaseReq.fromObject(object.baseRequest);
          }
          if (object.appid != null)
            message.appid = String(object.appid);
          if (object.roomId != null)
            message.roomId = String(object.roomId);
          if (object.wxpkgInfo != null)
            message.wxpkgInfo = String(object.wxpkgInfo);
          return message;
        };
        WARemoteDebug_DevJoinRoomReq.toObject = function toObject(message, options) {
          if (!options)
            options = {};
          var object = {};
          if (options.defaults) {
            object.baseRequest = null;
            object.appid = "";
            object.roomId = "";
            object.wxpkgInfo = "";
          }
          if (message.baseRequest != null && message.hasOwnProperty("baseRequest"))
            object.baseRequest = $root.mmbizwxadevremote.WARemoteDebug_BaseReq.toObject(message.baseRequest, options);
          if (message.appid != null && message.hasOwnProperty("appid"))
            object.appid = message.appid;
          if (message.roomId != null && message.hasOwnProperty("roomId"))
            object.roomId = message.roomId;
          if (message.wxpkgInfo != null && message.hasOwnProperty("wxpkgInfo"))
            object.wxpkgInfo = message.wxpkgInfo;
          return object;
        };
        WARemoteDebug_DevJoinRoomReq.prototype.toJSON = function toJSON() {
          return this.constructor.toObject(this, $protobuf.util.toJSONOptions);
        };
        return WARemoteDebug_DevJoinRoomReq;
      })();
      mmbizwxadevremote.WARemoteDebug_DevJoinRoomResp = (function() {
        function WARemoteDebug_DevJoinRoomResp(properties) {
          if (properties) {
            for (var keys = Object.keys(properties), i = 0; i < keys.length; ++i)
              if (properties[keys[i]] != null)
                this[keys[i]] = properties[keys[i]];
          }
        }
        WARemoteDebug_DevJoinRoomResp.prototype.baseResponse = null;
        WARemoteDebug_DevJoinRoomResp.create = function create(properties) {
          return new WARemoteDebug_DevJoinRoomResp(properties);
        };
        WARemoteDebug_DevJoinRoomResp.encode = function encode(message, writer) {
          if (!writer)
            writer = $Writer.create();
          $root.mmbizwxadevremote.WARemoteDebug_BaseResp.encode(message.baseResponse, writer.uint32(
            /* id 1, wireType 2 =*/
            10
          ).fork()).ldelim();
          return writer;
        };
        WARemoteDebug_DevJoinRoomResp.encodeDelimited = function encodeDelimited(message, writer) {
          return this.encode(message, writer).ldelim();
        };
        WARemoteDebug_DevJoinRoomResp.decode = function decode(reader, length) {
          if (!(reader instanceof $Reader))
            reader = $Reader.create(reader);
          var end = length === void 0 ? reader.len : reader.pos + length, message = new $root.mmbizwxadevremote.WARemoteDebug_DevJoinRoomResp();
          while (reader.pos < end) {
            var tag = reader.uint32();
            switch (tag >>> 3) {
              case 1:
                message.baseResponse = $root.mmbizwxadevremote.WARemoteDebug_BaseResp.decode(reader, reader.uint32());
                break;
              default:
                reader.skipType(tag & 7);
                break;
            }
          }
          if (!message.hasOwnProperty("baseResponse"))
            throw $util.ProtocolError("missing required 'baseResponse'", {
              instance: message
            });
          return message;
        };
        WARemoteDebug_DevJoinRoomResp.decodeDelimited = function decodeDelimited(reader) {
          if (!(reader instanceof $Reader))
            reader = new $Reader(reader);
          return this.decode(reader, reader.uint32());
        };
        WARemoteDebug_DevJoinRoomResp.verify = function verify(message) {
          if (typeof message !== "object" || message === null)
            return "object expected";
          var error = $root.mmbizwxadevremote.WARemoteDebug_BaseResp.verify(message.baseResponse);
          if (error)
            return "baseResponse." + error;
          return null;
        };
        WARemoteDebug_DevJoinRoomResp.fromObject = function fromObject(object) {
          if (object instanceof $root.mmbizwxadevremote.WARemoteDebug_DevJoinRoomResp)
            return object;
          var message = new $root.mmbizwxadevremote.WARemoteDebug_DevJoinRoomResp();
          if (object.baseResponse != null) {
            if (typeof object.baseResponse !== "object")
              throw TypeError(".mmbizwxadevremote.WARemoteDebug_DevJoinRoomResp.baseResponse: object expected");
            message.baseResponse = $root.mmbizwxadevremote.WARemoteDebug_BaseResp.fromObject(object.baseResponse);
          }
          return message;
        };
        WARemoteDebug_DevJoinRoomResp.toObject = function toObject(message, options) {
          if (!options)
            options = {};
          var object = {};
          if (options.defaults)
            object.baseResponse = null;
          if (message.baseResponse != null && message.hasOwnProperty("baseResponse"))
            object.baseResponse = $root.mmbizwxadevremote.WARemoteDebug_BaseResp.toObject(message.baseResponse, options);
          return object;
        };
        WARemoteDebug_DevJoinRoomResp.prototype.toJSON = function toJSON() {
          return this.constructor.toObject(this, $protobuf.util.toJSONOptions);
        };
        return WARemoteDebug_DevJoinRoomResp;
      })();
      mmbizwxadevremote.WARemoteDebug_WxQuitRoomReq = (function() {
        function WARemoteDebug_WxQuitRoomReq(properties) {
          if (properties) {
            for (var keys = Object.keys(properties), i = 0; i < keys.length; ++i)
              if (properties[keys[i]] != null)
                this[keys[i]] = properties[keys[i]];
          }
        }
        WARemoteDebug_WxQuitRoomReq.prototype.baseRequest = null;
        WARemoteDebug_WxQuitRoomReq.create = function create(properties) {
          return new WARemoteDebug_WxQuitRoomReq(properties);
        };
        WARemoteDebug_WxQuitRoomReq.encode = function encode(message, writer) {
          if (!writer)
            writer = $Writer.create();
          $root.mmbizwxadevremote.WARemoteDebug_BaseReq.encode(message.baseRequest, writer.uint32(
            /* id 1, wireType 2 =*/
            10
          ).fork()).ldelim();
          return writer;
        };
        WARemoteDebug_WxQuitRoomReq.encodeDelimited = function encodeDelimited(message, writer) {
          return this.encode(message, writer).ldelim();
        };
        WARemoteDebug_WxQuitRoomReq.decode = function decode(reader, length) {
          if (!(reader instanceof $Reader))
            reader = $Reader.create(reader);
          var end = length === void 0 ? reader.len : reader.pos + length, message = new $root.mmbizwxadevremote.WARemoteDebug_WxQuitRoomReq();
          while (reader.pos < end) {
            var tag = reader.uint32();
            switch (tag >>> 3) {
              case 1:
                message.baseRequest = $root.mmbizwxadevremote.WARemoteDebug_BaseReq.decode(reader, reader.uint32());
                break;
              default:
                reader.skipType(tag & 7);
                break;
            }
          }
          if (!message.hasOwnProperty("baseRequest"))
            throw $util.ProtocolError("missing required 'baseRequest'", {
              instance: message
            });
          return message;
        };
        WARemoteDebug_WxQuitRoomReq.decodeDelimited = function decodeDelimited(reader) {
          if (!(reader instanceof $Reader))
            reader = new $Reader(reader);
          return this.decode(reader, reader.uint32());
        };
        WARemoteDebug_WxQuitRoomReq.verify = function verify(message) {
          if (typeof message !== "object" || message === null)
            return "object expected";
          var error = $root.mmbizwxadevremote.WARemoteDebug_BaseReq.verify(message.baseRequest);
          if (error)
            return "baseRequest." + error;
          return null;
        };
        WARemoteDebug_WxQuitRoomReq.fromObject = function fromObject(object) {
          if (object instanceof $root.mmbizwxadevremote.WARemoteDebug_WxQuitRoomReq)
            return object;
          var message = new $root.mmbizwxadevremote.WARemoteDebug_WxQuitRoomReq();
          if (object.baseRequest != null) {
            if (typeof object.baseRequest !== "object")
              throw TypeError(".mmbizwxadevremote.WARemoteDebug_WxQuitRoomReq.baseRequest: object expected");
            message.baseRequest = $root.mmbizwxadevremote.WARemoteDebug_BaseReq.fromObject(object.baseRequest);
          }
          return message;
        };
        WARemoteDebug_WxQuitRoomReq.toObject = function toObject(message, options) {
          if (!options)
            options = {};
          var object = {};
          if (options.defaults)
            object.baseRequest = null;
          if (message.baseRequest != null && message.hasOwnProperty("baseRequest"))
            object.baseRequest = $root.mmbizwxadevremote.WARemoteDebug_BaseReq.toObject(message.baseRequest, options);
          return object;
        };
        WARemoteDebug_WxQuitRoomReq.prototype.toJSON = function toJSON() {
          return this.constructor.toObject(this, $protobuf.util.toJSONOptions);
        };
        return WARemoteDebug_WxQuitRoomReq;
      })();
      mmbizwxadevremote.WARemoteDebug_WxQuitRoomResp = (function() {
        function WARemoteDebug_WxQuitRoomResp(properties) {
          if (properties) {
            for (var keys = Object.keys(properties), i = 0; i < keys.length; ++i)
              if (properties[keys[i]] != null)
                this[keys[i]] = properties[keys[i]];
          }
        }
        WARemoteDebug_WxQuitRoomResp.prototype.baseResponse = null;
        WARemoteDebug_WxQuitRoomResp.create = function create(properties) {
          return new WARemoteDebug_WxQuitRoomResp(properties);
        };
        WARemoteDebug_WxQuitRoomResp.encode = function encode(message, writer) {
          if (!writer)
            writer = $Writer.create();
          $root.mmbizwxadevremote.WARemoteDebug_BaseResp.encode(message.baseResponse, writer.uint32(
            /* id 1, wireType 2 =*/
            10
          ).fork()).ldelim();
          return writer;
        };
        WARemoteDebug_WxQuitRoomResp.encodeDelimited = function encodeDelimited(message, writer) {
          return this.encode(message, writer).ldelim();
        };
        WARemoteDebug_WxQuitRoomResp.decode = function decode(reader, length) {
          if (!(reader instanceof $Reader))
            reader = $Reader.create(reader);
          var end = length === void 0 ? reader.len : reader.pos + length, message = new $root.mmbizwxadevremote.WARemoteDebug_WxQuitRoomResp();
          while (reader.pos < end) {
            var tag = reader.uint32();
            switch (tag >>> 3) {
              case 1:
                message.baseResponse = $root.mmbizwxadevremote.WARemoteDebug_BaseResp.decode(reader, reader.uint32());
                break;
              default:
                reader.skipType(tag & 7);
                break;
            }
          }
          if (!message.hasOwnProperty("baseResponse"))
            throw $util.ProtocolError("missing required 'baseResponse'", {
              instance: message
            });
          return message;
        };
        WARemoteDebug_WxQuitRoomResp.decodeDelimited = function decodeDelimited(reader) {
          if (!(reader instanceof $Reader))
            reader = new $Reader(reader);
          return this.decode(reader, reader.uint32());
        };
        WARemoteDebug_WxQuitRoomResp.verify = function verify(message) {
          if (typeof message !== "object" || message === null)
            return "object expected";
          var error = $root.mmbizwxadevremote.WARemoteDebug_BaseResp.verify(message.baseResponse);
          if (error)
            return "baseResponse." + error;
          return null;
        };
        WARemoteDebug_WxQuitRoomResp.fromObject = function fromObject(object) {
          if (object instanceof $root.mmbizwxadevremote.WARemoteDebug_WxQuitRoomResp)
            return object;
          var message = new $root.mmbizwxadevremote.WARemoteDebug_WxQuitRoomResp();
          if (object.baseResponse != null) {
            if (typeof object.baseResponse !== "object")
              throw TypeError(".mmbizwxadevremote.WARemoteDebug_WxQuitRoomResp.baseResponse: object expected");
            message.baseResponse = $root.mmbizwxadevremote.WARemoteDebug_BaseResp.fromObject(object.baseResponse);
          }
          return message;
        };
        WARemoteDebug_WxQuitRoomResp.toObject = function toObject(message, options) {
          if (!options)
            options = {};
          var object = {};
          if (options.defaults)
            object.baseResponse = null;
          if (message.baseResponse != null && message.hasOwnProperty("baseResponse"))
            object.baseResponse = $root.mmbizwxadevremote.WARemoteDebug_BaseResp.toObject(message.baseResponse, options);
          return object;
        };
        WARemoteDebug_WxQuitRoomResp.prototype.toJSON = function toJSON() {
          return this.constructor.toObject(this, $protobuf.util.toJSONOptions);
        };
        return WARemoteDebug_WxQuitRoomResp;
      })();
      mmbizwxadevremote.WARemoteDebug_DevQuitRoomReq = (function() {
        function WARemoteDebug_DevQuitRoomReq(properties) {
          if (properties) {
            for (var keys = Object.keys(properties), i = 0; i < keys.length; ++i)
              if (properties[keys[i]] != null)
                this[keys[i]] = properties[keys[i]];
          }
        }
        WARemoteDebug_DevQuitRoomReq.prototype.baseRequest = null;
        WARemoteDebug_DevQuitRoomReq.create = function create(properties) {
          return new WARemoteDebug_DevQuitRoomReq(properties);
        };
        WARemoteDebug_DevQuitRoomReq.encode = function encode(message, writer) {
          if (!writer)
            writer = $Writer.create();
          $root.mmbizwxadevremote.WARemoteDebug_BaseReq.encode(message.baseRequest, writer.uint32(
            /* id 1, wireType 2 =*/
            10
          ).fork()).ldelim();
          return writer;
        };
        WARemoteDebug_DevQuitRoomReq.encodeDelimited = function encodeDelimited(message, writer) {
          return this.encode(message, writer).ldelim();
        };
        WARemoteDebug_DevQuitRoomReq.decode = function decode(reader, length) {
          if (!(reader instanceof $Reader))
            reader = $Reader.create(reader);
          var end = length === void 0 ? reader.len : reader.pos + length, message = new $root.mmbizwxadevremote.WARemoteDebug_DevQuitRoomReq();
          while (reader.pos < end) {
            var tag = reader.uint32();
            switch (tag >>> 3) {
              case 1:
                message.baseRequest = $root.mmbizwxadevremote.WARemoteDebug_BaseReq.decode(reader, reader.uint32());
                break;
              default:
                reader.skipType(tag & 7);
                break;
            }
          }
          if (!message.hasOwnProperty("baseRequest"))
            throw $util.ProtocolError("missing required 'baseRequest'", {
              instance: message
            });
          return message;
        };
        WARemoteDebug_DevQuitRoomReq.decodeDelimited = function decodeDelimited(reader) {
          if (!(reader instanceof $Reader))
            reader = new $Reader(reader);
          return this.decode(reader, reader.uint32());
        };
        WARemoteDebug_DevQuitRoomReq.verify = function verify(message) {
          if (typeof message !== "object" || message === null)
            return "object expected";
          var error = $root.mmbizwxadevremote.WARemoteDebug_BaseReq.verify(message.baseRequest);
          if (error)
            return "baseRequest." + error;
          return null;
        };
        WARemoteDebug_DevQuitRoomReq.fromObject = function fromObject(object) {
          if (object instanceof $root.mmbizwxadevremote.WARemoteDebug_DevQuitRoomReq)
            return object;
          var message = new $root.mmbizwxadevremote.WARemoteDebug_DevQuitRoomReq();
          if (object.baseRequest != null) {
            if (typeof object.baseRequest !== "object")
              throw TypeError(".mmbizwxadevremote.WARemoteDebug_DevQuitRoomReq.baseRequest: object expected");
            message.baseRequest = $root.mmbizwxadevremote.WARemoteDebug_BaseReq.fromObject(object.baseRequest);
          }
          return message;
        };
        WARemoteDebug_DevQuitRoomReq.toObject = function toObject(message, options) {
          if (!options)
            options = {};
          var object = {};
          if (options.defaults)
            object.baseRequest = null;
          if (message.baseRequest != null && message.hasOwnProperty("baseRequest"))
            object.baseRequest = $root.mmbizwxadevremote.WARemoteDebug_BaseReq.toObject(message.baseRequest, options);
          return object;
        };
        WARemoteDebug_DevQuitRoomReq.prototype.toJSON = function toJSON() {
          return this.constructor.toObject(this, $protobuf.util.toJSONOptions);
        };
        return WARemoteDebug_DevQuitRoomReq;
      })();
      mmbizwxadevremote.WARemoteDebug_DevQuitRoomResp = (function() {
        function WARemoteDebug_DevQuitRoomResp(properties) {
          if (properties) {
            for (var keys = Object.keys(properties), i = 0; i < keys.length; ++i)
              if (properties[keys[i]] != null)
                this[keys[i]] = properties[keys[i]];
          }
        }
        WARemoteDebug_DevQuitRoomResp.prototype.baseResponse = null;
        WARemoteDebug_DevQuitRoomResp.create = function create(properties) {
          return new WARemoteDebug_DevQuitRoomResp(properties);
        };
        WARemoteDebug_DevQuitRoomResp.encode = function encode(message, writer) {
          if (!writer)
            writer = $Writer.create();
          $root.mmbizwxadevremote.WARemoteDebug_BaseResp.encode(message.baseResponse, writer.uint32(
            /* id 1, wireType 2 =*/
            10
          ).fork()).ldelim();
          return writer;
        };
        WARemoteDebug_DevQuitRoomResp.encodeDelimited = function encodeDelimited(message, writer) {
          return this.encode(message, writer).ldelim();
        };
        WARemoteDebug_DevQuitRoomResp.decode = function decode(reader, length) {
          if (!(reader instanceof $Reader))
            reader = $Reader.create(reader);
          var end = length === void 0 ? reader.len : reader.pos + length, message = new $root.mmbizwxadevremote.WARemoteDebug_DevQuitRoomResp();
          while (reader.pos < end) {
            var tag = reader.uint32();
            switch (tag >>> 3) {
              case 1:
                message.baseResponse = $root.mmbizwxadevremote.WARemoteDebug_BaseResp.decode(reader, reader.uint32());
                break;
              default:
                reader.skipType(tag & 7);
                break;
            }
          }
          if (!message.hasOwnProperty("baseResponse"))
            throw $util.ProtocolError("missing required 'baseResponse'", {
              instance: message
            });
          return message;
        };
        WARemoteDebug_DevQuitRoomResp.decodeDelimited = function decodeDelimited(reader) {
          if (!(reader instanceof $Reader))
            reader = new $Reader(reader);
          return this.decode(reader, reader.uint32());
        };
        WARemoteDebug_DevQuitRoomResp.verify = function verify(message) {
          if (typeof message !== "object" || message === null)
            return "object expected";
          var error = $root.mmbizwxadevremote.WARemoteDebug_BaseResp.verify(message.baseResponse);
          if (error)
            return "baseResponse." + error;
          return null;
        };
        WARemoteDebug_DevQuitRoomResp.fromObject = function fromObject(object) {
          if (object instanceof $root.mmbizwxadevremote.WARemoteDebug_DevQuitRoomResp)
            return object;
          var message = new $root.mmbizwxadevremote.WARemoteDebug_DevQuitRoomResp();
          if (object.baseResponse != null) {
            if (typeof object.baseResponse !== "object")
              throw TypeError(".mmbizwxadevremote.WARemoteDebug_DevQuitRoomResp.baseResponse: object expected");
            message.baseResponse = $root.mmbizwxadevremote.WARemoteDebug_BaseResp.fromObject(object.baseResponse);
          }
          return message;
        };
        WARemoteDebug_DevQuitRoomResp.toObject = function toObject(message, options) {
          if (!options)
            options = {};
          var object = {};
          if (options.defaults)
            object.baseResponse = null;
          if (message.baseResponse != null && message.hasOwnProperty("baseResponse"))
            object.baseResponse = $root.mmbizwxadevremote.WARemoteDebug_BaseResp.toObject(message.baseResponse, options);
          return object;
        };
        WARemoteDebug_DevQuitRoomResp.prototype.toJSON = function toJSON() {
          return this.constructor.toObject(this, $protobuf.util.toJSONOptions);
        };
        return WARemoteDebug_DevQuitRoomResp;
      })();
      mmbizwxadevremote.WARemoteDebug_WxSyncMessageReq = (function() {
        function WARemoteDebug_WxSyncMessageReq(properties) {
          if (properties) {
            for (var keys = Object.keys(properties), i = 0; i < keys.length; ++i)
              if (properties[keys[i]] != null)
                this[keys[i]] = properties[keys[i]];
          }
        }
        WARemoteDebug_WxSyncMessageReq.prototype.baseRequest = null;
        WARemoteDebug_WxSyncMessageReq.prototype.minSeq = 0;
        WARemoteDebug_WxSyncMessageReq.prototype.maxSeq = 0;
        WARemoteDebug_WxSyncMessageReq.create = function create(properties) {
          return new WARemoteDebug_WxSyncMessageReq(properties);
        };
        WARemoteDebug_WxSyncMessageReq.encode = function encode(message, writer) {
          if (!writer)
            writer = $Writer.create();
          $root.mmbizwxadevremote.WARemoteDebug_BaseReq.encode(message.baseRequest, writer.uint32(
            /* id 1, wireType 2 =*/
            10
          ).fork()).ldelim();
          if (message.minSeq != null && message.hasOwnProperty("minSeq"))
            writer.uint32(
              /* id 2, wireType 0 =*/
              16
            ).uint32(message.minSeq);
          if (message.maxSeq != null && message.hasOwnProperty("maxSeq"))
            writer.uint32(
              /* id 3, wireType 0 =*/
              24
            ).uint32(message.maxSeq);
          return writer;
        };
        WARemoteDebug_WxSyncMessageReq.encodeDelimited = function encodeDelimited(message, writer) {
          return this.encode(message, writer).ldelim();
        };
        WARemoteDebug_WxSyncMessageReq.decode = function decode(reader, length) {
          if (!(reader instanceof $Reader))
            reader = $Reader.create(reader);
          var end = length === void 0 ? reader.len : reader.pos + length, message = new $root.mmbizwxadevremote.WARemoteDebug_WxSyncMessageReq();
          while (reader.pos < end) {
            var tag = reader.uint32();
            switch (tag >>> 3) {
              case 1:
                message.baseRequest = $root.mmbizwxadevremote.WARemoteDebug_BaseReq.decode(reader, reader.uint32());
                break;
              case 2:
                message.minSeq = reader.uint32();
                break;
              case 3:
                message.maxSeq = reader.uint32();
                break;
              default:
                reader.skipType(tag & 7);
                break;
            }
          }
          if (!message.hasOwnProperty("baseRequest"))
            throw $util.ProtocolError("missing required 'baseRequest'", {
              instance: message
            });
          return message;
        };
        WARemoteDebug_WxSyncMessageReq.decodeDelimited = function decodeDelimited(reader) {
          if (!(reader instanceof $Reader))
            reader = new $Reader(reader);
          return this.decode(reader, reader.uint32());
        };
        WARemoteDebug_WxSyncMessageReq.verify = function verify(message) {
          if (typeof message !== "object" || message === null)
            return "object expected";
          var error = $root.mmbizwxadevremote.WARemoteDebug_BaseReq.verify(message.baseRequest);
          if (error)
            return "baseRequest." + error;
          if (message.minSeq != null && message.hasOwnProperty("minSeq")) {
            if (!$util.isInteger(message.minSeq))
              return "minSeq: integer expected";
          }
          if (message.maxSeq != null && message.hasOwnProperty("maxSeq")) {
            if (!$util.isInteger(message.maxSeq))
              return "maxSeq: integer expected";
          }
          return null;
        };
        WARemoteDebug_WxSyncMessageReq.fromObject = function fromObject(object) {
          if (object instanceof $root.mmbizwxadevremote.WARemoteDebug_WxSyncMessageReq)
            return object;
          var message = new $root.mmbizwxadevremote.WARemoteDebug_WxSyncMessageReq();
          if (object.baseRequest != null) {
            if (typeof object.baseRequest !== "object")
              throw TypeError(".mmbizwxadevremote.WARemoteDebug_WxSyncMessageReq.baseRequest: object expected");
            message.baseRequest = $root.mmbizwxadevremote.WARemoteDebug_BaseReq.fromObject(object.baseRequest);
          }
          if (object.minSeq != null)
            message.minSeq = object.minSeq >>> 0;
          if (object.maxSeq != null)
            message.maxSeq = object.maxSeq >>> 0;
          return message;
        };
        WARemoteDebug_WxSyncMessageReq.toObject = function toObject(message, options) {
          if (!options)
            options = {};
          var object = {};
          if (options.defaults) {
            object.baseRequest = null;
            object.minSeq = 0;
            object.maxSeq = 0;
          }
          if (message.baseRequest != null && message.hasOwnProperty("baseRequest"))
            object.baseRequest = $root.mmbizwxadevremote.WARemoteDebug_BaseReq.toObject(message.baseRequest, options);
          if (message.minSeq != null && message.hasOwnProperty("minSeq"))
            object.minSeq = message.minSeq;
          if (message.maxSeq != null && message.hasOwnProperty("maxSeq"))
            object.maxSeq = message.maxSeq;
          return object;
        };
        WARemoteDebug_WxSyncMessageReq.prototype.toJSON = function toJSON() {
          return this.constructor.toObject(this, $protobuf.util.toJSONOptions);
        };
        return WARemoteDebug_WxSyncMessageReq;
      })();
      mmbizwxadevremote.WARemoteDebug_WxSyncMessageResp = (function() {
        function WARemoteDebug_WxSyncMessageResp(properties) {
          this.debugMessageList = [];
          if (properties) {
            for (var keys = Object.keys(properties), i = 0; i < keys.length; ++i)
              if (properties[keys[i]] != null)
                this[keys[i]] = properties[keys[i]];
          }
        }
        WARemoteDebug_WxSyncMessageResp.prototype.baseResponse = null;
        WARemoteDebug_WxSyncMessageResp.prototype.debugMessageList = $util.emptyArray;
        WARemoteDebug_WxSyncMessageResp.prototype.sendAck = 0;
        WARemoteDebug_WxSyncMessageResp.create = function create(properties) {
          return new WARemoteDebug_WxSyncMessageResp(properties);
        };
        WARemoteDebug_WxSyncMessageResp.encode = function encode(message, writer) {
          if (!writer)
            writer = $Writer.create();
          $root.mmbizwxadevremote.WARemoteDebug_BaseResp.encode(message.baseResponse, writer.uint32(
            /* id 1, wireType 2 =*/
            10
          ).fork()).ldelim();
          if (message.debugMessageList != null && message.debugMessageList.length)
            for (var i = 0; i < message.debugMessageList.length; ++i)
              $root.mmbizwxadevremote.WARemoteDebug_DebugMessage.encode(message.debugMessageList[i], writer.uint32(
                /* id 2, wireType 2 =*/
                18
              ).fork()).ldelim();
          if (message.sendAck != null && message.hasOwnProperty("sendAck"))
            writer.uint32(
              /* id 3, wireType 0 =*/
              24
            ).uint32(message.sendAck);
          return writer;
        };
        WARemoteDebug_WxSyncMessageResp.encodeDelimited = function encodeDelimited(message, writer) {
          return this.encode(message, writer).ldelim();
        };
        WARemoteDebug_WxSyncMessageResp.decode = function decode(reader, length) {
          if (!(reader instanceof $Reader))
            reader = $Reader.create(reader);
          var end = length === void 0 ? reader.len : reader.pos + length, message = new $root.mmbizwxadevremote.WARemoteDebug_WxSyncMessageResp();
          while (reader.pos < end) {
            var tag = reader.uint32();
            switch (tag >>> 3) {
              case 1:
                message.baseResponse = $root.mmbizwxadevremote.WARemoteDebug_BaseResp.decode(reader, reader.uint32());
                break;
              case 2:
                if (!(message.debugMessageList && message.debugMessageList.length))
                  message.debugMessageList = [];
                message.debugMessageList.push($root.mmbizwxadevremote.WARemoteDebug_DebugMessage.decode(reader, reader.uint32()));
                break;
              case 3:
                message.sendAck = reader.uint32();
                break;
              default:
                reader.skipType(tag & 7);
                break;
            }
          }
          if (!message.hasOwnProperty("baseResponse"))
            throw $util.ProtocolError("missing required 'baseResponse'", {
              instance: message
            });
          return message;
        };
        WARemoteDebug_WxSyncMessageResp.decodeDelimited = function decodeDelimited(reader) {
          if (!(reader instanceof $Reader))
            reader = new $Reader(reader);
          return this.decode(reader, reader.uint32());
        };
        WARemoteDebug_WxSyncMessageResp.verify = function verify(message) {
          if (typeof message !== "object" || message === null)
            return "object expected";
          var error = $root.mmbizwxadevremote.WARemoteDebug_BaseResp.verify(message.baseResponse);
          if (error)
            return "baseResponse." + error;
          if (message.debugMessageList != null && message.hasOwnProperty("debugMessageList")) {
            if (!Array.isArray(message.debugMessageList))
              return "debugMessageList: array expected";
            for (var i = 0; i < message.debugMessageList.length; ++i) {
              error = $root.mmbizwxadevremote.WARemoteDebug_DebugMessage.verify(message.debugMessageList[i]);
              if (error)
                return "debugMessageList." + error;
            }
          }
          if (message.sendAck != null && message.hasOwnProperty("sendAck")) {
            if (!$util.isInteger(message.sendAck))
              return "sendAck: integer expected";
          }
          return null;
        };
        WARemoteDebug_WxSyncMessageResp.fromObject = function fromObject(object) {
          if (object instanceof $root.mmbizwxadevremote.WARemoteDebug_WxSyncMessageResp)
            return object;
          var message = new $root.mmbizwxadevremote.WARemoteDebug_WxSyncMessageResp();
          if (object.baseResponse != null) {
            if (typeof object.baseResponse !== "object")
              throw TypeError(".mmbizwxadevremote.WARemoteDebug_WxSyncMessageResp.baseResponse: object expected");
            message.baseResponse = $root.mmbizwxadevremote.WARemoteDebug_BaseResp.fromObject(object.baseResponse);
          }
          if (object.debugMessageList) {
            if (!Array.isArray(object.debugMessageList))
              throw TypeError(".mmbizwxadevremote.WARemoteDebug_WxSyncMessageResp.debugMessageList: array expected");
            message.debugMessageList = [];
            for (var i = 0; i < object.debugMessageList.length; ++i) {
              if (typeof object.debugMessageList[i] !== "object")
                throw TypeError(".mmbizwxadevremote.WARemoteDebug_WxSyncMessageResp.debugMessageList: object expected");
              message.debugMessageList[i] = $root.mmbizwxadevremote.WARemoteDebug_DebugMessage.fromObject(object.debugMessageList[i]);
            }
          }
          if (object.sendAck != null)
            message.sendAck = object.sendAck >>> 0;
          return message;
        };
        WARemoteDebug_WxSyncMessageResp.toObject = function toObject(message, options) {
          if (!options)
            options = {};
          var object = {};
          if (options.arrays || options.defaults)
            object.debugMessageList = [];
          if (options.defaults) {
            object.baseResponse = null;
            object.sendAck = 0;
          }
          if (message.baseResponse != null && message.hasOwnProperty("baseResponse"))
            object.baseResponse = $root.mmbizwxadevremote.WARemoteDebug_BaseResp.toObject(message.baseResponse, options);
          if (message.debugMessageList && message.debugMessageList.length) {
            object.debugMessageList = [];
            for (var j = 0; j < message.debugMessageList.length; ++j)
              object.debugMessageList[j] = $root.mmbizwxadevremote.WARemoteDebug_DebugMessage.toObject(message.debugMessageList[j], options);
          }
          if (message.sendAck != null && message.hasOwnProperty("sendAck"))
            object.sendAck = message.sendAck;
          return object;
        };
        WARemoteDebug_WxSyncMessageResp.prototype.toJSON = function toJSON() {
          return this.constructor.toObject(this, $protobuf.util.toJSONOptions);
        };
        return WARemoteDebug_WxSyncMessageResp;
      })();
      mmbizwxadevremote.WARemoteDebug_DevSyncMessageReq = (function() {
        function WARemoteDebug_DevSyncMessageReq(properties) {
          if (properties) {
            for (var keys = Object.keys(properties), i = 0; i < keys.length; ++i)
              if (properties[keys[i]] != null)
                this[keys[i]] = properties[keys[i]];
          }
        }
        WARemoteDebug_DevSyncMessageReq.prototype.baseRequest = null;
        WARemoteDebug_DevSyncMessageReq.prototype.minSeq = 0;
        WARemoteDebug_DevSyncMessageReq.prototype.maxSeq = 0;
        WARemoteDebug_DevSyncMessageReq.create = function create(properties) {
          return new WARemoteDebug_DevSyncMessageReq(properties);
        };
        WARemoteDebug_DevSyncMessageReq.encode = function encode(message, writer) {
          if (!writer)
            writer = $Writer.create();
          $root.mmbizwxadevremote.WARemoteDebug_BaseReq.encode(message.baseRequest, writer.uint32(
            /* id 1, wireType 2 =*/
            10
          ).fork()).ldelim();
          if (message.minSeq != null && message.hasOwnProperty("minSeq"))
            writer.uint32(
              /* id 2, wireType 0 =*/
              16
            ).uint32(message.minSeq);
          if (message.maxSeq != null && message.hasOwnProperty("maxSeq"))
            writer.uint32(
              /* id 3, wireType 0 =*/
              24
            ).uint32(message.maxSeq);
          return writer;
        };
        WARemoteDebug_DevSyncMessageReq.encodeDelimited = function encodeDelimited(message, writer) {
          return this.encode(message, writer).ldelim();
        };
        WARemoteDebug_DevSyncMessageReq.decode = function decode(reader, length) {
          if (!(reader instanceof $Reader))
            reader = $Reader.create(reader);
          var end = length === void 0 ? reader.len : reader.pos + length, message = new $root.mmbizwxadevremote.WARemoteDebug_DevSyncMessageReq();
          while (reader.pos < end) {
            var tag = reader.uint32();
            switch (tag >>> 3) {
              case 1:
                message.baseRequest = $root.mmbizwxadevremote.WARemoteDebug_BaseReq.decode(reader, reader.uint32());
                break;
              case 2:
                message.minSeq = reader.uint32();
                break;
              case 3:
                message.maxSeq = reader.uint32();
                break;
              default:
                reader.skipType(tag & 7);
                break;
            }
          }
          if (!message.hasOwnProperty("baseRequest"))
            throw $util.ProtocolError("missing required 'baseRequest'", {
              instance: message
            });
          return message;
        };
        WARemoteDebug_DevSyncMessageReq.decodeDelimited = function decodeDelimited(reader) {
          if (!(reader instanceof $Reader))
            reader = new $Reader(reader);
          return this.decode(reader, reader.uint32());
        };
        WARemoteDebug_DevSyncMessageReq.verify = function verify(message) {
          if (typeof message !== "object" || message === null)
            return "object expected";
          var error = $root.mmbizwxadevremote.WARemoteDebug_BaseReq.verify(message.baseRequest);
          if (error)
            return "baseRequest." + error;
          if (message.minSeq != null && message.hasOwnProperty("minSeq")) {
            if (!$util.isInteger(message.minSeq))
              return "minSeq: integer expected";
          }
          if (message.maxSeq != null && message.hasOwnProperty("maxSeq")) {
            if (!$util.isInteger(message.maxSeq))
              return "maxSeq: integer expected";
          }
          return null;
        };
        WARemoteDebug_DevSyncMessageReq.fromObject = function fromObject(object) {
          if (object instanceof $root.mmbizwxadevremote.WARemoteDebug_DevSyncMessageReq)
            return object;
          var message = new $root.mmbizwxadevremote.WARemoteDebug_DevSyncMessageReq();
          if (object.baseRequest != null) {
            if (typeof object.baseRequest !== "object")
              throw TypeError(".mmbizwxadevremote.WARemoteDebug_DevSyncMessageReq.baseRequest: object expected");
            message.baseRequest = $root.mmbizwxadevremote.WARemoteDebug_BaseReq.fromObject(object.baseRequest);
          }
          if (object.minSeq != null)
            message.minSeq = object.minSeq >>> 0;
          if (object.maxSeq != null)
            message.maxSeq = object.maxSeq >>> 0;
          return message;
        };
        WARemoteDebug_DevSyncMessageReq.toObject = function toObject(message, options) {
          if (!options)
            options = {};
          var object = {};
          if (options.defaults) {
            object.baseRequest = null;
            object.minSeq = 0;
            object.maxSeq = 0;
          }
          if (message.baseRequest != null && message.hasOwnProperty("baseRequest"))
            object.baseRequest = $root.mmbizwxadevremote.WARemoteDebug_BaseReq.toObject(message.baseRequest, options);
          if (message.minSeq != null && message.hasOwnProperty("minSeq"))
            object.minSeq = message.minSeq;
          if (message.maxSeq != null && message.hasOwnProperty("maxSeq"))
            object.maxSeq = message.maxSeq;
          return object;
        };
        WARemoteDebug_DevSyncMessageReq.prototype.toJSON = function toJSON() {
          return this.constructor.toObject(this, $protobuf.util.toJSONOptions);
        };
        return WARemoteDebug_DevSyncMessageReq;
      })();
      mmbizwxadevremote.WARemoteDebug_DevSyncMessageResp = (function() {
        function WARemoteDebug_DevSyncMessageResp(properties) {
          this.debugMessageList = [];
          if (properties) {
            for (var keys = Object.keys(properties), i = 0; i < keys.length; ++i)
              if (properties[keys[i]] != null)
                this[keys[i]] = properties[keys[i]];
          }
        }
        WARemoteDebug_DevSyncMessageResp.prototype.baseResponse = null;
        WARemoteDebug_DevSyncMessageResp.prototype.debugMessageList = $util.emptyArray;
        WARemoteDebug_DevSyncMessageResp.prototype.sendAck = 0;
        WARemoteDebug_DevSyncMessageResp.create = function create(properties) {
          return new WARemoteDebug_DevSyncMessageResp(properties);
        };
        WARemoteDebug_DevSyncMessageResp.encode = function encode(message, writer) {
          if (!writer)
            writer = $Writer.create();
          $root.mmbizwxadevremote.WARemoteDebug_BaseResp.encode(message.baseResponse, writer.uint32(
            /* id 1, wireType 2 =*/
            10
          ).fork()).ldelim();
          if (message.debugMessageList != null && message.debugMessageList.length)
            for (var i = 0; i < message.debugMessageList.length; ++i)
              $root.mmbizwxadevremote.WARemoteDebug_DebugMessage.encode(message.debugMessageList[i], writer.uint32(
                /* id 2, wireType 2 =*/
                18
              ).fork()).ldelim();
          if (message.sendAck != null && message.hasOwnProperty("sendAck"))
            writer.uint32(
              /* id 3, wireType 0 =*/
              24
            ).uint32(message.sendAck);
          return writer;
        };
        WARemoteDebug_DevSyncMessageResp.encodeDelimited = function encodeDelimited(message, writer) {
          return this.encode(message, writer).ldelim();
        };
        WARemoteDebug_DevSyncMessageResp.decode = function decode(reader, length) {
          if (!(reader instanceof $Reader))
            reader = $Reader.create(reader);
          var end = length === void 0 ? reader.len : reader.pos + length, message = new $root.mmbizwxadevremote.WARemoteDebug_DevSyncMessageResp();
          while (reader.pos < end) {
            var tag = reader.uint32();
            switch (tag >>> 3) {
              case 1:
                message.baseResponse = $root.mmbizwxadevremote.WARemoteDebug_BaseResp.decode(reader, reader.uint32());
                break;
              case 2:
                if (!(message.debugMessageList && message.debugMessageList.length))
                  message.debugMessageList = [];
                message.debugMessageList.push($root.mmbizwxadevremote.WARemoteDebug_DebugMessage.decode(reader, reader.uint32()));
                break;
              case 3:
                message.sendAck = reader.uint32();
                break;
              default:
                reader.skipType(tag & 7);
                break;
            }
          }
          if (!message.hasOwnProperty("baseResponse"))
            throw $util.ProtocolError("missing required 'baseResponse'", {
              instance: message
            });
          return message;
        };
        WARemoteDebug_DevSyncMessageResp.decodeDelimited = function decodeDelimited(reader) {
          if (!(reader instanceof $Reader))
            reader = new $Reader(reader);
          return this.decode(reader, reader.uint32());
        };
        WARemoteDebug_DevSyncMessageResp.verify = function verify(message) {
          if (typeof message !== "object" || message === null)
            return "object expected";
          var error = $root.mmbizwxadevremote.WARemoteDebug_BaseResp.verify(message.baseResponse);
          if (error)
            return "baseResponse." + error;
          if (message.debugMessageList != null && message.hasOwnProperty("debugMessageList")) {
            if (!Array.isArray(message.debugMessageList))
              return "debugMessageList: array expected";
            for (var i = 0; i < message.debugMessageList.length; ++i) {
              error = $root.mmbizwxadevremote.WARemoteDebug_DebugMessage.verify(message.debugMessageList[i]);
              if (error)
                return "debugMessageList." + error;
            }
          }
          if (message.sendAck != null && message.hasOwnProperty("sendAck")) {
            if (!$util.isInteger(message.sendAck))
              return "sendAck: integer expected";
          }
          return null;
        };
        WARemoteDebug_DevSyncMessageResp.fromObject = function fromObject(object) {
          if (object instanceof $root.mmbizwxadevremote.WARemoteDebug_DevSyncMessageResp)
            return object;
          var message = new $root.mmbizwxadevremote.WARemoteDebug_DevSyncMessageResp();
          if (object.baseResponse != null) {
            if (typeof object.baseResponse !== "object")
              throw TypeError(".mmbizwxadevremote.WARemoteDebug_DevSyncMessageResp.baseResponse: object expected");
            message.baseResponse = $root.mmbizwxadevremote.WARemoteDebug_BaseResp.fromObject(object.baseResponse);
          }
          if (object.debugMessageList) {
            if (!Array.isArray(object.debugMessageList))
              throw TypeError(".mmbizwxadevremote.WARemoteDebug_DevSyncMessageResp.debugMessageList: array expected");
            message.debugMessageList = [];
            for (var i = 0; i < object.debugMessageList.length; ++i) {
              if (typeof object.debugMessageList[i] !== "object")
                throw TypeError(".mmbizwxadevremote.WARemoteDebug_DevSyncMessageResp.debugMessageList: object expected");
              message.debugMessageList[i] = $root.mmbizwxadevremote.WARemoteDebug_DebugMessage.fromObject(object.debugMessageList[i]);
            }
          }
          if (object.sendAck != null)
            message.sendAck = object.sendAck >>> 0;
          return message;
        };
        WARemoteDebug_DevSyncMessageResp.toObject = function toObject(message, options) {
          if (!options)
            options = {};
          var object = {};
          if (options.arrays || options.defaults)
            object.debugMessageList = [];
          if (options.defaults) {
            object.baseResponse = null;
            object.sendAck = 0;
          }
          if (message.baseResponse != null && message.hasOwnProperty("baseResponse"))
            object.baseResponse = $root.mmbizwxadevremote.WARemoteDebug_BaseResp.toObject(message.baseResponse, options);
          if (message.debugMessageList && message.debugMessageList.length) {
            object.debugMessageList = [];
            for (var j = 0; j < message.debugMessageList.length; ++j)
              object.debugMessageList[j] = $root.mmbizwxadevremote.WARemoteDebug_DebugMessage.toObject(message.debugMessageList[j], options);
          }
          if (message.sendAck != null && message.hasOwnProperty("sendAck"))
            object.sendAck = message.sendAck;
          return object;
        };
        WARemoteDebug_DevSyncMessageResp.prototype.toJSON = function toJSON() {
          return this.constructor.toObject(this, $protobuf.util.toJSONOptions);
        };
        return WARemoteDebug_DevSyncMessageResp;
      })();
      mmbizwxadevremote.WARemoteDebug_MethodWithArgs = (function() {
        function WARemoteDebug_MethodWithArgs(properties) {
          this.methodArgList = [];
          if (properties) {
            for (var keys = Object.keys(properties), i = 0; i < keys.length; ++i)
              if (properties[keys[i]] != null)
                this[keys[i]] = properties[keys[i]];
          }
        }
        WARemoteDebug_MethodWithArgs.prototype.methodName = "";
        WARemoteDebug_MethodWithArgs.prototype.methodArgList = $util.emptyArray;
        WARemoteDebug_MethodWithArgs.create = function create(properties) {
          return new WARemoteDebug_MethodWithArgs(properties);
        };
        WARemoteDebug_MethodWithArgs.encode = function encode(message, writer) {
          if (!writer)
            writer = $Writer.create();
          if (message.methodName != null && message.hasOwnProperty("methodName"))
            writer.uint32(
              /* id 1, wireType 2 =*/
              10
            ).string(message.methodName);
          if (message.methodArgList != null && message.methodArgList.length)
            for (var i = 0; i < message.methodArgList.length; ++i)
              writer.uint32(
                /* id 2, wireType 2 =*/
                18
              ).string(message.methodArgList[i]);
          return writer;
        };
        WARemoteDebug_MethodWithArgs.encodeDelimited = function encodeDelimited(message, writer) {
          return this.encode(message, writer).ldelim();
        };
        WARemoteDebug_MethodWithArgs.decode = function decode(reader, length) {
          if (!(reader instanceof $Reader))
            reader = $Reader.create(reader);
          var end = length === void 0 ? reader.len : reader.pos + length, message = new $root.mmbizwxadevremote.WARemoteDebug_MethodWithArgs();
          while (reader.pos < end) {
            var tag = reader.uint32();
            switch (tag >>> 3) {
              case 1:
                message.methodName = reader.string();
                break;
              case 2:
                if (!(message.methodArgList && message.methodArgList.length))
                  message.methodArgList = [];
                message.methodArgList.push(reader.string());
                break;
              default:
                reader.skipType(tag & 7);
                break;
            }
          }
          return message;
        };
        WARemoteDebug_MethodWithArgs.decodeDelimited = function decodeDelimited(reader) {
          if (!(reader instanceof $Reader))
            reader = new $Reader(reader);
          return this.decode(reader, reader.uint32());
        };
        WARemoteDebug_MethodWithArgs.verify = function verify(message) {
          if (typeof message !== "object" || message === null)
            return "object expected";
          if (message.methodName != null && message.hasOwnProperty("methodName")) {
            if (!$util.isString(message.methodName))
              return "methodName: string expected";
          }
          if (message.methodArgList != null && message.hasOwnProperty("methodArgList")) {
            if (!Array.isArray(message.methodArgList))
              return "methodArgList: array expected";
            for (var i = 0; i < message.methodArgList.length; ++i)
              if (!$util.isString(message.methodArgList[i]))
                return "methodArgList: string[] expected";
          }
          return null;
        };
        WARemoteDebug_MethodWithArgs.fromObject = function fromObject(object) {
          if (object instanceof $root.mmbizwxadevremote.WARemoteDebug_MethodWithArgs)
            return object;
          var message = new $root.mmbizwxadevremote.WARemoteDebug_MethodWithArgs();
          if (object.methodName != null)
            message.methodName = String(object.methodName);
          if (object.methodArgList) {
            if (!Array.isArray(object.methodArgList))
              throw TypeError(".mmbizwxadevremote.WARemoteDebug_MethodWithArgs.methodArgList: array expected");
            message.methodArgList = [];
            for (var i = 0; i < object.methodArgList.length; ++i)
              message.methodArgList[i] = String(object.methodArgList[i]);
          }
          return message;
        };
        WARemoteDebug_MethodWithArgs.toObject = function toObject(message, options) {
          if (!options)
            options = {};
          var object = {};
          if (options.arrays || options.defaults)
            object.methodArgList = [];
          if (options.defaults)
            object.methodName = "";
          if (message.methodName != null && message.hasOwnProperty("methodName"))
            object.methodName = message.methodName;
          if (message.methodArgList && message.methodArgList.length) {
            object.methodArgList = [];
            for (var j = 0; j < message.methodArgList.length; ++j)
              object.methodArgList[j] = message.methodArgList[j];
          }
          return object;
        };
        WARemoteDebug_MethodWithArgs.prototype.toJSON = function toJSON() {
          return this.constructor.toObject(this, $protobuf.util.toJSONOptions);
        };
        return WARemoteDebug_MethodWithArgs;
      })();
      mmbizwxadevremote.WARemoteDebug_RegisterInterface = (function() {
        function WARemoteDebug_RegisterInterface(properties) {
          this.objMethodList = [];
          if (properties) {
            for (var keys = Object.keys(properties), i = 0; i < keys.length; ++i)
              if (properties[keys[i]] != null)
                this[keys[i]] = properties[keys[i]];
          }
        }
        WARemoteDebug_RegisterInterface.prototype.objName = "";
        WARemoteDebug_RegisterInterface.prototype.objMethodList = $util.emptyArray;
        WARemoteDebug_RegisterInterface.create = function create(properties) {
          return new WARemoteDebug_RegisterInterface(properties);
        };
        WARemoteDebug_RegisterInterface.encode = function encode(message, writer) {
          if (!writer)
            writer = $Writer.create();
          if (message.objName != null && message.hasOwnProperty("objName"))
            writer.uint32(
              /* id 1, wireType 2 =*/
              10
            ).string(message.objName);
          if (message.objMethodList != null && message.objMethodList.length)
            for (var i = 0; i < message.objMethodList.length; ++i)
              $root.mmbizwxadevremote.WARemoteDebug_MethodWithArgs.encode(message.objMethodList[i], writer.uint32(
                /* id 2, wireType 2 =*/
                18
              ).fork()).ldelim();
          return writer;
        };
        WARemoteDebug_RegisterInterface.encodeDelimited = function encodeDelimited(message, writer) {
          return this.encode(message, writer).ldelim();
        };
        WARemoteDebug_RegisterInterface.decode = function decode(reader, length) {
          if (!(reader instanceof $Reader))
            reader = $Reader.create(reader);
          var end = length === void 0 ? reader.len : reader.pos + length, message = new $root.mmbizwxadevremote.WARemoteDebug_RegisterInterface();
          while (reader.pos < end) {
            var tag = reader.uint32();
            switch (tag >>> 3) {
              case 1:
                message.objName = reader.string();
                break;
              case 2:
                if (!(message.objMethodList && message.objMethodList.length))
                  message.objMethodList = [];
                message.objMethodList.push($root.mmbizwxadevremote.WARemoteDebug_MethodWithArgs.decode(reader, reader.uint32()));
                break;
              default:
                reader.skipType(tag & 7);
                break;
            }
          }
          return message;
        };
        WARemoteDebug_RegisterInterface.decodeDelimited = function decodeDelimited(reader) {
          if (!(reader instanceof $Reader))
            reader = new $Reader(reader);
          return this.decode(reader, reader.uint32());
        };
        WARemoteDebug_RegisterInterface.verify = function verify(message) {
          if (typeof message !== "object" || message === null)
            return "object expected";
          if (message.objName != null && message.hasOwnProperty("objName")) {
            if (!$util.isString(message.objName))
              return "objName: string expected";
          }
          if (message.objMethodList != null && message.hasOwnProperty("objMethodList")) {
            if (!Array.isArray(message.objMethodList))
              return "objMethodList: array expected";
            for (var i = 0; i < message.objMethodList.length; ++i) {
              var error = $root.mmbizwxadevremote.WARemoteDebug_MethodWithArgs.verify(message.objMethodList[i]);
              if (error)
                return "objMethodList." + error;
            }
          }
          return null;
        };
        WARemoteDebug_RegisterInterface.fromObject = function fromObject(object) {
          if (object instanceof $root.mmbizwxadevremote.WARemoteDebug_RegisterInterface)
            return object;
          var message = new $root.mmbizwxadevremote.WARemoteDebug_RegisterInterface();
          if (object.objName != null)
            message.objName = String(object.objName);
          if (object.objMethodList) {
            if (!Array.isArray(object.objMethodList))
              throw TypeError(".mmbizwxadevremote.WARemoteDebug_RegisterInterface.objMethodList: array expected");
            message.objMethodList = [];
            for (var i = 0; i < object.objMethodList.length; ++i) {
              if (typeof object.objMethodList[i] !== "object")
                throw TypeError(".mmbizwxadevremote.WARemoteDebug_RegisterInterface.objMethodList: object expected");
              message.objMethodList[i] = $root.mmbizwxadevremote.WARemoteDebug_MethodWithArgs.fromObject(object.objMethodList[i]);
            }
          }
          return message;
        };
        WARemoteDebug_RegisterInterface.toObject = function toObject(message, options) {
          if (!options)
            options = {};
          var object = {};
          if (options.arrays || options.defaults)
            object.objMethodList = [];
          if (options.defaults)
            object.objName = "";
          if (message.objName != null && message.hasOwnProperty("objName"))
            object.objName = message.objName;
          if (message.objMethodList && message.objMethodList.length) {
            object.objMethodList = [];
            for (var j = 0; j < message.objMethodList.length; ++j)
              object.objMethodList[j] = $root.mmbizwxadevremote.WARemoteDebug_MethodWithArgs.toObject(message.objMethodList[j], options);
          }
          return object;
        };
        WARemoteDebug_RegisterInterface.prototype.toJSON = function toJSON() {
          return this.constructor.toObject(this, $protobuf.util.toJSONOptions);
        };
        return WARemoteDebug_RegisterInterface;
      })();
      mmbizwxadevremote.WARemoteDebug_DeviceInfo = (function() {
        function WARemoteDebug_DeviceInfo(properties) {
          if (properties) {
            for (var keys = Object.keys(properties), i = 0; i < keys.length; ++i)
              if (properties[keys[i]] != null)
                this[keys[i]] = properties[keys[i]];
          }
        }
        WARemoteDebug_DeviceInfo.prototype.deviceName = "";
        WARemoteDebug_DeviceInfo.prototype.deviceModel = "";
        WARemoteDebug_DeviceInfo.prototype.systemVersion = "";
        WARemoteDebug_DeviceInfo.prototype.wechatVersion = "";
        WARemoteDebug_DeviceInfo.prototype.publibVersion = 0;
        WARemoteDebug_DeviceInfo.prototype.screenWidth = 0;
        WARemoteDebug_DeviceInfo.prototype.pixelRatio = 0;
        WARemoteDebug_DeviceInfo.prototype.userAgent = "";
        WARemoteDebug_DeviceInfo.create = function create(properties) {
          return new WARemoteDebug_DeviceInfo(properties);
        };
        WARemoteDebug_DeviceInfo.encode = function encode(message, writer) {
          if (!writer)
            writer = $Writer.create();
          if (message.deviceName != null && message.hasOwnProperty("deviceName"))
            writer.uint32(
              /* id 1, wireType 2 =*/
              10
            ).string(message.deviceName);
          if (message.deviceModel != null && message.hasOwnProperty("deviceModel"))
            writer.uint32(
              /* id 2, wireType 2 =*/
              18
            ).string(message.deviceModel);
          if (message.systemVersion != null && message.hasOwnProperty("systemVersion"))
            writer.uint32(
              /* id 3, wireType 2 =*/
              26
            ).string(message.systemVersion);
          if (message.wechatVersion != null && message.hasOwnProperty("wechatVersion"))
            writer.uint32(
              /* id 4, wireType 2 =*/
              34
            ).string(message.wechatVersion);
          if (message.publibVersion != null && message.hasOwnProperty("publibVersion"))
            writer.uint32(
              /* id 5, wireType 0 =*/
              40
            ).uint32(message.publibVersion);
          if (message.screenWidth != null && message.hasOwnProperty("screenWidth"))
            writer.uint32(
              /* id 6, wireType 5 =*/
              53
            ).float(message.screenWidth);
          if (message.pixelRatio != null && message.hasOwnProperty("pixelRatio"))
            writer.uint32(
              /* id 7, wireType 5 =*/
              61
            ).float(message.pixelRatio);
          if (message.userAgent != null && message.hasOwnProperty("userAgent"))
            writer.uint32(
              /* id 8, wireType 2 =*/
              66
            ).string(message.userAgent);
          return writer;
        };
        WARemoteDebug_DeviceInfo.encodeDelimited = function encodeDelimited(message, writer) {
          return this.encode(message, writer).ldelim();
        };
        WARemoteDebug_DeviceInfo.decode = function decode(reader, length) {
          if (!(reader instanceof $Reader))
            reader = $Reader.create(reader);
          var end = length === void 0 ? reader.len : reader.pos + length, message = new $root.mmbizwxadevremote.WARemoteDebug_DeviceInfo();
          while (reader.pos < end) {
            var tag = reader.uint32();
            switch (tag >>> 3) {
              case 1:
                message.deviceName = reader.string();
                break;
              case 2:
                message.deviceModel = reader.string();
                break;
              case 3:
                message.systemVersion = reader.string();
                break;
              case 4:
                message.wechatVersion = reader.string();
                break;
              case 5:
                message.publibVersion = reader.uint32();
                break;
              case 6:
                message.screenWidth = reader.float();
                break;
              case 7:
                message.pixelRatio = reader.float();
                break;
              case 8:
                message.userAgent = reader.string();
                break;
              default:
                reader.skipType(tag & 7);
                break;
            }
          }
          return message;
        };
        WARemoteDebug_DeviceInfo.decodeDelimited = function decodeDelimited(reader) {
          if (!(reader instanceof $Reader))
            reader = new $Reader(reader);
          return this.decode(reader, reader.uint32());
        };
        WARemoteDebug_DeviceInfo.verify = function verify(message) {
          if (typeof message !== "object" || message === null)
            return "object expected";
          if (message.deviceName != null && message.hasOwnProperty("deviceName")) {
            if (!$util.isString(message.deviceName))
              return "deviceName: string expected";
          }
          if (message.deviceModel != null && message.hasOwnProperty("deviceModel")) {
            if (!$util.isString(message.deviceModel))
              return "deviceModel: string expected";
          }
          if (message.systemVersion != null && message.hasOwnProperty("systemVersion")) {
            if (!$util.isString(message.systemVersion))
              return "systemVersion: string expected";
          }
          if (message.wechatVersion != null && message.hasOwnProperty("wechatVersion")) {
            if (!$util.isString(message.wechatVersion))
              return "wechatVersion: string expected";
          }
          if (message.publibVersion != null && message.hasOwnProperty("publibVersion")) {
            if (!$util.isInteger(message.publibVersion))
              return "publibVersion: integer expected";
          }
          if (message.screenWidth != null && message.hasOwnProperty("screenWidth")) {
            if (typeof message.screenWidth !== "number")
              return "screenWidth: number expected";
          }
          if (message.pixelRatio != null && message.hasOwnProperty("pixelRatio")) {
            if (typeof message.pixelRatio !== "number")
              return "pixelRatio: number expected";
          }
          if (message.userAgent != null && message.hasOwnProperty("userAgent")) {
            if (!$util.isString(message.userAgent))
              return "userAgent: string expected";
          }
          return null;
        };
        WARemoteDebug_DeviceInfo.fromObject = function fromObject(object) {
          if (object instanceof $root.mmbizwxadevremote.WARemoteDebug_DeviceInfo)
            return object;
          var message = new $root.mmbizwxadevremote.WARemoteDebug_DeviceInfo();
          if (object.deviceName != null)
            message.deviceName = String(object.deviceName);
          if (object.deviceModel != null)
            message.deviceModel = String(object.deviceModel);
          if (object.systemVersion != null)
            message.systemVersion = String(object.systemVersion);
          if (object.wechatVersion != null)
            message.wechatVersion = String(object.wechatVersion);
          if (object.publibVersion != null)
            message.publibVersion = object.publibVersion >>> 0;
          if (object.screenWidth != null)
            message.screenWidth = Number(object.screenWidth);
          if (object.pixelRatio != null)
            message.pixelRatio = Number(object.pixelRatio);
          if (object.userAgent != null)
            message.userAgent = String(object.userAgent);
          return message;
        };
        WARemoteDebug_DeviceInfo.toObject = function toObject(message, options) {
          if (!options)
            options = {};
          var object = {};
          if (options.defaults) {
            object.deviceName = "";
            object.deviceModel = "";
            object.systemVersion = "";
            object.wechatVersion = "";
            object.publibVersion = 0;
            object.screenWidth = 0;
            object.pixelRatio = 0;
            object.userAgent = "";
          }
          if (message.deviceName != null && message.hasOwnProperty("deviceName"))
            object.deviceName = message.deviceName;
          if (message.deviceModel != null && message.hasOwnProperty("deviceModel"))
            object.deviceModel = message.deviceModel;
          if (message.systemVersion != null && message.hasOwnProperty("systemVersion"))
            object.systemVersion = message.systemVersion;
          if (message.wechatVersion != null && message.hasOwnProperty("wechatVersion"))
            object.wechatVersion = message.wechatVersion;
          if (message.publibVersion != null && message.hasOwnProperty("publibVersion"))
            object.publibVersion = message.publibVersion;
          if (message.screenWidth != null && message.hasOwnProperty("screenWidth"))
            object.screenWidth = options.json && !isFinite(message.screenWidth) ? String(message.screenWidth) : message.screenWidth;
          if (message.pixelRatio != null && message.hasOwnProperty("pixelRatio"))
            object.pixelRatio = options.json && !isFinite(message.pixelRatio) ? String(message.pixelRatio) : message.pixelRatio;
          if (message.userAgent != null && message.hasOwnProperty("userAgent"))
            object.userAgent = message.userAgent;
          return object;
        };
        WARemoteDebug_DeviceInfo.prototype.toJSON = function toJSON() {
          return this.constructor.toObject(this, $protobuf.util.toJSONOptions);
        };
        return WARemoteDebug_DeviceInfo;
      })();
      mmbizwxadevremote.WARemoteDebug_SetupContext = (function() {
        function WARemoteDebug_SetupContext(properties) {
          if (properties) {
            for (var keys = Object.keys(properties), i = 0; i < keys.length; ++i)
              if (properties[keys[i]] != null)
                this[keys[i]] = properties[keys[i]];
          }
        }
        WARemoteDebug_SetupContext.prototype.registerInterface = null;
        WARemoteDebug_SetupContext.prototype.deviceInfo = null;
        WARemoteDebug_SetupContext.prototype.configureJs = "";
        WARemoteDebug_SetupContext.prototype.publicJsMd5 = "";
        WARemoteDebug_SetupContext.prototype.threeJsMd5 = "";
        WARemoteDebug_SetupContext.prototype.supportCompressAlgo = 0;
        WARemoteDebug_SetupContext.create = function create(properties) {
          return new WARemoteDebug_SetupContext(properties);
        };
        WARemoteDebug_SetupContext.encode = function encode(message, writer) {
          if (!writer)
            writer = $Writer.create();
          if (message.registerInterface != null && message.hasOwnProperty("registerInterface"))
            $root.mmbizwxadevremote.WARemoteDebug_RegisterInterface.encode(message.registerInterface, writer.uint32(
              /* id 1, wireType 2 =*/
              10
            ).fork()).ldelim();
          if (message.deviceInfo != null && message.hasOwnProperty("deviceInfo"))
            $root.mmbizwxadevremote.WARemoteDebug_DeviceInfo.encode(message.deviceInfo, writer.uint32(
              /* id 2, wireType 2 =*/
              18
            ).fork()).ldelim();
          if (message.configureJs != null && message.hasOwnProperty("configureJs"))
            writer.uint32(
              /* id 3, wireType 2 =*/
              26
            ).string(message.configureJs);
          if (message.publicJsMd5 != null && message.hasOwnProperty("publicJsMd5"))
            writer.uint32(
              /* id 4, wireType 2 =*/
              34
            ).string(message.publicJsMd5);
          if (message.threeJsMd5 != null && message.hasOwnProperty("threeJsMd5"))
            writer.uint32(
              /* id 5, wireType 2 =*/
              42
            ).string(message.threeJsMd5);
          if (message.supportCompressAlgo != null && message.hasOwnProperty("supportCompressAlgo"))
            writer.uint32(
              /* id 6, wireType 0 =*/
              48
            ).uint32(message.supportCompressAlgo);
          return writer;
        };
        WARemoteDebug_SetupContext.encodeDelimited = function encodeDelimited(message, writer) {
          return this.encode(message, writer).ldelim();
        };
        WARemoteDebug_SetupContext.decode = function decode(reader, length) {
          if (!(reader instanceof $Reader))
            reader = $Reader.create(reader);
          var end = length === void 0 ? reader.len : reader.pos + length, message = new $root.mmbizwxadevremote.WARemoteDebug_SetupContext();
          while (reader.pos < end) {
            var tag = reader.uint32();
            switch (tag >>> 3) {
              case 1:
                message.registerInterface = $root.mmbizwxadevremote.WARemoteDebug_RegisterInterface.decode(reader, reader.uint32());
                break;
              case 2:
                message.deviceInfo = $root.mmbizwxadevremote.WARemoteDebug_DeviceInfo.decode(reader, reader.uint32());
                break;
              case 3:
                message.configureJs = reader.string();
                break;
              case 4:
                message.publicJsMd5 = reader.string();
                break;
              case 5:
                message.threeJsMd5 = reader.string();
                break;
              case 6:
                message.supportCompressAlgo = reader.uint32();
                break;
              default:
                reader.skipType(tag & 7);
                break;
            }
          }
          return message;
        };
        WARemoteDebug_SetupContext.decodeDelimited = function decodeDelimited(reader) {
          if (!(reader instanceof $Reader))
            reader = new $Reader(reader);
          return this.decode(reader, reader.uint32());
        };
        WARemoteDebug_SetupContext.verify = function verify(message) {
          if (typeof message !== "object" || message === null)
            return "object expected";
          if (message.registerInterface != null && message.hasOwnProperty("registerInterface")) {
            var error = $root.mmbizwxadevremote.WARemoteDebug_RegisterInterface.verify(message.registerInterface);
            if (error)
              return "registerInterface." + error;
          }
          if (message.deviceInfo != null && message.hasOwnProperty("deviceInfo")) {
            error = $root.mmbizwxadevremote.WARemoteDebug_DeviceInfo.verify(message.deviceInfo);
            if (error)
              return "deviceInfo." + error;
          }
          if (message.configureJs != null && message.hasOwnProperty("configureJs")) {
            if (!$util.isString(message.configureJs))
              return "configureJs: string expected";
          }
          if (message.publicJsMd5 != null && message.hasOwnProperty("publicJsMd5")) {
            if (!$util.isString(message.publicJsMd5))
              return "publicJsMd5: string expected";
          }
          if (message.threeJsMd5 != null && message.hasOwnProperty("threeJsMd5")) {
            if (!$util.isString(message.threeJsMd5))
              return "threeJsMd5: string expected";
          }
          if (message.supportCompressAlgo != null && message.hasOwnProperty("supportCompressAlgo")) {
            if (!$util.isInteger(message.supportCompressAlgo))
              return "supportCompressAlgo: integer expected";
          }
          return null;
        };
        WARemoteDebug_SetupContext.fromObject = function fromObject(object) {
          if (object instanceof $root.mmbizwxadevremote.WARemoteDebug_SetupContext)
            return object;
          var message = new $root.mmbizwxadevremote.WARemoteDebug_SetupContext();
          if (object.registerInterface != null) {
            if (typeof object.registerInterface !== "object")
              throw TypeError(".mmbizwxadevremote.WARemoteDebug_SetupContext.registerInterface: object expected");
            message.registerInterface = $root.mmbizwxadevremote.WARemoteDebug_RegisterInterface.fromObject(object.registerInterface);
          }
          if (object.deviceInfo != null) {
            if (typeof object.deviceInfo !== "object")
              throw TypeError(".mmbizwxadevremote.WARemoteDebug_SetupContext.deviceInfo: object expected");
            message.deviceInfo = $root.mmbizwxadevremote.WARemoteDebug_DeviceInfo.fromObject(object.deviceInfo);
          }
          if (object.configureJs != null)
            message.configureJs = String(object.configureJs);
          if (object.publicJsMd5 != null)
            message.publicJsMd5 = String(object.publicJsMd5);
          if (object.threeJsMd5 != null)
            message.threeJsMd5 = String(object.threeJsMd5);
          if (object.supportCompressAlgo != null)
            message.supportCompressAlgo = object.supportCompressAlgo >>> 0;
          return message;
        };
        WARemoteDebug_SetupContext.toObject = function toObject(message, options) {
          if (!options)
            options = {};
          var object = {};
          if (options.defaults) {
            object.registerInterface = null;
            object.deviceInfo = null;
            object.configureJs = "";
            object.publicJsMd5 = "";
            object.threeJsMd5 = "";
            object.supportCompressAlgo = 0;
          }
          if (message.registerInterface != null && message.hasOwnProperty("registerInterface"))
            object.registerInterface = $root.mmbizwxadevremote.WARemoteDebug_RegisterInterface.toObject(message.registerInterface, options);
          if (message.deviceInfo != null && message.hasOwnProperty("deviceInfo"))
            object.deviceInfo = $root.mmbizwxadevremote.WARemoteDebug_DeviceInfo.toObject(message.deviceInfo, options);
          if (message.configureJs != null && message.hasOwnProperty("configureJs"))
            object.configureJs = message.configureJs;
          if (message.publicJsMd5 != null && message.hasOwnProperty("publicJsMd5"))
            object.publicJsMd5 = message.publicJsMd5;
          if (message.threeJsMd5 != null && message.hasOwnProperty("threeJsMd5"))
            object.threeJsMd5 = message.threeJsMd5;
          if (message.supportCompressAlgo != null && message.hasOwnProperty("supportCompressAlgo"))
            object.supportCompressAlgo = message.supportCompressAlgo;
          return object;
        };
        WARemoteDebug_SetupContext.prototype.toJSON = function toJSON() {
          return this.constructor.toObject(this, $protobuf.util.toJSONOptions);
        };
        return WARemoteDebug_SetupContext;
      })();
      mmbizwxadevremote.WARemoteDebug_CallInterface = (function() {
        function WARemoteDebug_CallInterface(properties) {
          this.methodArgList = [];
          if (properties) {
            for (var keys = Object.keys(properties), i = 0; i < keys.length; ++i)
              if (properties[keys[i]] != null)
                this[keys[i]] = properties[keys[i]];
          }
        }
        WARemoteDebug_CallInterface.prototype.objName = "";
        WARemoteDebug_CallInterface.prototype.methodName = "";
        WARemoteDebug_CallInterface.prototype.methodArgList = $util.emptyArray;
        WARemoteDebug_CallInterface.prototype.callId = 0;
        WARemoteDebug_CallInterface.create = function create(properties) {
          return new WARemoteDebug_CallInterface(properties);
        };
        WARemoteDebug_CallInterface.encode = function encode(message, writer) {
          if (!writer)
            writer = $Writer.create();
          if (message.objName != null && message.hasOwnProperty("objName"))
            writer.uint32(
              /* id 1, wireType 2 =*/
              10
            ).string(message.objName);
          if (message.methodName != null && message.hasOwnProperty("methodName"))
            writer.uint32(
              /* id 2, wireType 2 =*/
              18
            ).string(message.methodName);
          if (message.methodArgList != null && message.methodArgList.length)
            for (var i = 0; i < message.methodArgList.length; ++i)
              writer.uint32(
                /* id 3, wireType 2 =*/
                26
              ).string(message.methodArgList[i]);
          if (message.callId != null && message.hasOwnProperty("callId"))
            writer.uint32(
              /* id 4, wireType 0 =*/
              32
            ).uint32(message.callId);
          return writer;
        };
        WARemoteDebug_CallInterface.encodeDelimited = function encodeDelimited(message, writer) {
          return this.encode(message, writer).ldelim();
        };
        WARemoteDebug_CallInterface.decode = function decode(reader, length) {
          if (!(reader instanceof $Reader))
            reader = $Reader.create(reader);
          var end = length === void 0 ? reader.len : reader.pos + length, message = new $root.mmbizwxadevremote.WARemoteDebug_CallInterface();
          while (reader.pos < end) {
            var tag = reader.uint32();
            switch (tag >>> 3) {
              case 1:
                message.objName = reader.string();
                break;
              case 2:
                message.methodName = reader.string();
                break;
              case 3:
                if (!(message.methodArgList && message.methodArgList.length))
                  message.methodArgList = [];
                message.methodArgList.push(reader.string());
                break;
              case 4:
                message.callId = reader.uint32();
                break;
              default:
                reader.skipType(tag & 7);
                break;
            }
          }
          return message;
        };
        WARemoteDebug_CallInterface.decodeDelimited = function decodeDelimited(reader) {
          if (!(reader instanceof $Reader))
            reader = new $Reader(reader);
          return this.decode(reader, reader.uint32());
        };
        WARemoteDebug_CallInterface.verify = function verify(message) {
          if (typeof message !== "object" || message === null)
            return "object expected";
          if (message.objName != null && message.hasOwnProperty("objName")) {
            if (!$util.isString(message.objName))
              return "objName: string expected";
          }
          if (message.methodName != null && message.hasOwnProperty("methodName")) {
            if (!$util.isString(message.methodName))
              return "methodName: string expected";
          }
          if (message.methodArgList != null && message.hasOwnProperty("methodArgList")) {
            if (!Array.isArray(message.methodArgList))
              return "methodArgList: array expected";
            for (var i = 0; i < message.methodArgList.length; ++i)
              if (!$util.isString(message.methodArgList[i]))
                return "methodArgList: string[] expected";
          }
          if (message.callId != null && message.hasOwnProperty("callId")) {
            if (!$util.isInteger(message.callId))
              return "callId: integer expected";
          }
          return null;
        };
        WARemoteDebug_CallInterface.fromObject = function fromObject(object) {
          if (object instanceof $root.mmbizwxadevremote.WARemoteDebug_CallInterface)
            return object;
          var message = new $root.mmbizwxadevremote.WARemoteDebug_CallInterface();
          if (object.objName != null)
            message.objName = String(object.objName);
          if (object.methodName != null)
            message.methodName = String(object.methodName);
          if (object.methodArgList) {
            if (!Array.isArray(object.methodArgList))
              throw TypeError(".mmbizwxadevremote.WARemoteDebug_CallInterface.methodArgList: array expected");
            message.methodArgList = [];
            for (var i = 0; i < object.methodArgList.length; ++i)
              message.methodArgList[i] = String(object.methodArgList[i]);
          }
          if (object.callId != null)
            message.callId = object.callId >>> 0;
          return message;
        };
        WARemoteDebug_CallInterface.toObject = function toObject(message, options) {
          if (!options)
            options = {};
          var object = {};
          if (options.arrays || options.defaults)
            object.methodArgList = [];
          if (options.defaults) {
            object.objName = "";
            object.methodName = "";
            object.callId = 0;
          }
          if (message.objName != null && message.hasOwnProperty("objName"))
            object.objName = message.objName;
          if (message.methodName != null && message.hasOwnProperty("methodName"))
            object.methodName = message.methodName;
          if (message.methodArgList && message.methodArgList.length) {
            object.methodArgList = [];
            for (var j = 0; j < message.methodArgList.length; ++j)
              object.methodArgList[j] = message.methodArgList[j];
          }
          if (message.callId != null && message.hasOwnProperty("callId"))
            object.callId = message.callId;
          return object;
        };
        WARemoteDebug_CallInterface.prototype.toJSON = function toJSON() {
          return this.constructor.toObject(this, $protobuf.util.toJSONOptions);
        };
        return WARemoteDebug_CallInterface;
      })();
      mmbizwxadevremote.WARemoteDebug_CallInterfaceResult = (function() {
        function WARemoteDebug_CallInterfaceResult(properties) {
          if (properties) {
            for (var keys = Object.keys(properties), i = 0; i < keys.length; ++i)
              if (properties[keys[i]] != null)
                this[keys[i]] = properties[keys[i]];
          }
        }
        WARemoteDebug_CallInterfaceResult.prototype.ret = "";
        WARemoteDebug_CallInterfaceResult.prototype.callId = 0;
        WARemoteDebug_CallInterfaceResult.prototype.debugInfo = "";
        WARemoteDebug_CallInterfaceResult.create = function create(properties) {
          return new WARemoteDebug_CallInterfaceResult(properties);
        };
        WARemoteDebug_CallInterfaceResult.encode = function encode(message, writer) {
          if (!writer)
            writer = $Writer.create();
          if (message.ret != null && message.hasOwnProperty("ret"))
            writer.uint32(
              /* id 1, wireType 2 =*/
              10
            ).string(message.ret);
          if (message.callId != null && message.hasOwnProperty("callId"))
            writer.uint32(
              /* id 2, wireType 0 =*/
              16
            ).uint32(message.callId);
          if (message.debugInfo != null && message.hasOwnProperty("debugInfo"))
            writer.uint32(
              /* id 3, wireType 2 =*/
              26
            ).string(message.debugInfo);
          return writer;
        };
        WARemoteDebug_CallInterfaceResult.encodeDelimited = function encodeDelimited(message, writer) {
          return this.encode(message, writer).ldelim();
        };
        WARemoteDebug_CallInterfaceResult.decode = function decode(reader, length) {
          if (!(reader instanceof $Reader))
            reader = $Reader.create(reader);
          var end = length === void 0 ? reader.len : reader.pos + length, message = new $root.mmbizwxadevremote.WARemoteDebug_CallInterfaceResult();
          while (reader.pos < end) {
            var tag = reader.uint32();
            switch (tag >>> 3) {
              case 1:
                message.ret = reader.string();
                break;
              case 2:
                message.callId = reader.uint32();
                break;
              case 3:
                message.debugInfo = reader.string();
                break;
              default:
                reader.skipType(tag & 7);
                break;
            }
          }
          return message;
        };
        WARemoteDebug_CallInterfaceResult.decodeDelimited = function decodeDelimited(reader) {
          if (!(reader instanceof $Reader))
            reader = new $Reader(reader);
          return this.decode(reader, reader.uint32());
        };
        WARemoteDebug_CallInterfaceResult.verify = function verify(message) {
          if (typeof message !== "object" || message === null)
            return "object expected";
          if (message.ret != null && message.hasOwnProperty("ret")) {
            if (!$util.isString(message.ret))
              return "ret: string expected";
          }
          if (message.callId != null && message.hasOwnProperty("callId")) {
            if (!$util.isInteger(message.callId))
              return "callId: integer expected";
          }
          if (message.debugInfo != null && message.hasOwnProperty("debugInfo")) {
            if (!$util.isString(message.debugInfo))
              return "debugInfo: string expected";
          }
          return null;
        };
        WARemoteDebug_CallInterfaceResult.fromObject = function fromObject(object) {
          if (object instanceof $root.mmbizwxadevremote.WARemoteDebug_CallInterfaceResult)
            return object;
          var message = new $root.mmbizwxadevremote.WARemoteDebug_CallInterfaceResult();
          if (object.ret != null)
            message.ret = String(object.ret);
          if (object.callId != null)
            message.callId = object.callId >>> 0;
          if (object.debugInfo != null)
            message.debugInfo = String(object.debugInfo);
          return message;
        };
        WARemoteDebug_CallInterfaceResult.toObject = function toObject(message, options) {
          if (!options)
            options = {};
          var object = {};
          if (options.defaults) {
            object.ret = "";
            object.callId = 0;
            object.debugInfo = "";
          }
          if (message.ret != null && message.hasOwnProperty("ret"))
            object.ret = message.ret;
          if (message.callId != null && message.hasOwnProperty("callId"))
            object.callId = message.callId;
          if (message.debugInfo != null && message.hasOwnProperty("debugInfo"))
            object.debugInfo = message.debugInfo;
          return object;
        };
        WARemoteDebug_CallInterfaceResult.prototype.toJSON = function toJSON() {
          return this.constructor.toObject(this, $protobuf.util.toJSONOptions);
        };
        return WARemoteDebug_CallInterfaceResult;
      })();
      mmbizwxadevremote.WARemoteDebug_EvaluateJavascript = (function() {
        function WARemoteDebug_EvaluateJavascript(properties) {
          if (properties) {
            for (var keys = Object.keys(properties), i = 0; i < keys.length; ++i)
              if (properties[keys[i]] != null)
                this[keys[i]] = properties[keys[i]];
          }
        }
        WARemoteDebug_EvaluateJavascript.prototype.script = "";
        WARemoteDebug_EvaluateJavascript.prototype.evaluateId = 0;
        WARemoteDebug_EvaluateJavascript.prototype.debugInfo = "";
        WARemoteDebug_EvaluateJavascript.create = function create(properties) {
          return new WARemoteDebug_EvaluateJavascript(properties);
        };
        WARemoteDebug_EvaluateJavascript.encode = function encode(message, writer) {
          if (!writer)
            writer = $Writer.create();
          if (message.script != null && message.hasOwnProperty("script"))
            writer.uint32(
              /* id 1, wireType 2 =*/
              10
            ).string(message.script);
          if (message.evaluateId != null && message.hasOwnProperty("evaluateId"))
            writer.uint32(
              /* id 2, wireType 0 =*/
              16
            ).uint32(message.evaluateId);
          if (message.debugInfo != null && message.hasOwnProperty("debugInfo"))
            writer.uint32(
              /* id 3, wireType 2 =*/
              26
            ).string(message.debugInfo);
          return writer;
        };
        WARemoteDebug_EvaluateJavascript.encodeDelimited = function encodeDelimited(message, writer) {
          return this.encode(message, writer).ldelim();
        };
        WARemoteDebug_EvaluateJavascript.decode = function decode(reader, length) {
          if (!(reader instanceof $Reader))
            reader = $Reader.create(reader);
          var end = length === void 0 ? reader.len : reader.pos + length, message = new $root.mmbizwxadevremote.WARemoteDebug_EvaluateJavascript();
          while (reader.pos < end) {
            var tag = reader.uint32();
            switch (tag >>> 3) {
              case 1:
                message.script = reader.string();
                break;
              case 2:
                message.evaluateId = reader.uint32();
                break;
              case 3:
                message.debugInfo = reader.string();
                break;
              default:
                reader.skipType(tag & 7);
                break;
            }
          }
          return message;
        };
        WARemoteDebug_EvaluateJavascript.decodeDelimited = function decodeDelimited(reader) {
          if (!(reader instanceof $Reader))
            reader = new $Reader(reader);
          return this.decode(reader, reader.uint32());
        };
        WARemoteDebug_EvaluateJavascript.verify = function verify(message) {
          if (typeof message !== "object" || message === null)
            return "object expected";
          if (message.script != null && message.hasOwnProperty("script")) {
            if (!$util.isString(message.script))
              return "script: string expected";
          }
          if (message.evaluateId != null && message.hasOwnProperty("evaluateId")) {
            if (!$util.isInteger(message.evaluateId))
              return "evaluateId: integer expected";
          }
          if (message.debugInfo != null && message.hasOwnProperty("debugInfo")) {
            if (!$util.isString(message.debugInfo))
              return "debugInfo: string expected";
          }
          return null;
        };
        WARemoteDebug_EvaluateJavascript.fromObject = function fromObject(object) {
          if (object instanceof $root.mmbizwxadevremote.WARemoteDebug_EvaluateJavascript)
            return object;
          var message = new $root.mmbizwxadevremote.WARemoteDebug_EvaluateJavascript();
          if (object.script != null)
            message.script = String(object.script);
          if (object.evaluateId != null)
            message.evaluateId = object.evaluateId >>> 0;
          if (object.debugInfo != null)
            message.debugInfo = String(object.debugInfo);
          return message;
        };
        WARemoteDebug_EvaluateJavascript.toObject = function toObject(message, options) {
          if (!options)
            options = {};
          var object = {};
          if (options.defaults) {
            object.script = "";
            object.evaluateId = 0;
            object.debugInfo = "";
          }
          if (message.script != null && message.hasOwnProperty("script"))
            object.script = message.script;
          if (message.evaluateId != null && message.hasOwnProperty("evaluateId"))
            object.evaluateId = message.evaluateId;
          if (message.debugInfo != null && message.hasOwnProperty("debugInfo"))
            object.debugInfo = message.debugInfo;
          return object;
        };
        WARemoteDebug_EvaluateJavascript.prototype.toJSON = function toJSON() {
          return this.constructor.toObject(this, $protobuf.util.toJSONOptions);
        };
        return WARemoteDebug_EvaluateJavascript;
      })();
      mmbizwxadevremote.WARemoteDebug_EvaluateJavascriptResult = (function() {
        function WARemoteDebug_EvaluateJavascriptResult(properties) {
          if (properties) {
            for (var keys = Object.keys(properties), i = 0; i < keys.length; ++i)
              if (properties[keys[i]] != null)
                this[keys[i]] = properties[keys[i]];
          }
        }
        WARemoteDebug_EvaluateJavascriptResult.prototype.ret = "";
        WARemoteDebug_EvaluateJavascriptResult.prototype.evaluateId = 0;
        WARemoteDebug_EvaluateJavascriptResult.create = function create(properties) {
          return new WARemoteDebug_EvaluateJavascriptResult(properties);
        };
        WARemoteDebug_EvaluateJavascriptResult.encode = function encode(message, writer) {
          if (!writer)
            writer = $Writer.create();
          if (message.ret != null && message.hasOwnProperty("ret"))
            writer.uint32(
              /* id 1, wireType 2 =*/
              10
            ).string(message.ret);
          if (message.evaluateId != null && message.hasOwnProperty("evaluateId"))
            writer.uint32(
              /* id 2, wireType 0 =*/
              16
            ).uint32(message.evaluateId);
          return writer;
        };
        WARemoteDebug_EvaluateJavascriptResult.encodeDelimited = function encodeDelimited(message, writer) {
          return this.encode(message, writer).ldelim();
        };
        WARemoteDebug_EvaluateJavascriptResult.decode = function decode(reader, length) {
          if (!(reader instanceof $Reader))
            reader = $Reader.create(reader);
          var end = length === void 0 ? reader.len : reader.pos + length, message = new $root.mmbizwxadevremote.WARemoteDebug_EvaluateJavascriptResult();
          while (reader.pos < end) {
            var tag = reader.uint32();
            switch (tag >>> 3) {
              case 1:
                message.ret = reader.string();
                break;
              case 2:
                message.evaluateId = reader.uint32();
                break;
              default:
                reader.skipType(tag & 7);
                break;
            }
          }
          return message;
        };
        WARemoteDebug_EvaluateJavascriptResult.decodeDelimited = function decodeDelimited(reader) {
          if (!(reader instanceof $Reader))
            reader = new $Reader(reader);
          return this.decode(reader, reader.uint32());
        };
        WARemoteDebug_EvaluateJavascriptResult.verify = function verify(message) {
          if (typeof message !== "object" || message === null)
            return "object expected";
          if (message.ret != null && message.hasOwnProperty("ret")) {
            if (!$util.isString(message.ret))
              return "ret: string expected";
          }
          if (message.evaluateId != null && message.hasOwnProperty("evaluateId")) {
            if (!$util.isInteger(message.evaluateId))
              return "evaluateId: integer expected";
          }
          return null;
        };
        WARemoteDebug_EvaluateJavascriptResult.fromObject = function fromObject(object) {
          if (object instanceof $root.mmbizwxadevremote.WARemoteDebug_EvaluateJavascriptResult)
            return object;
          var message = new $root.mmbizwxadevremote.WARemoteDebug_EvaluateJavascriptResult();
          if (object.ret != null)
            message.ret = String(object.ret);
          if (object.evaluateId != null)
            message.evaluateId = object.evaluateId >>> 0;
          return message;
        };
        WARemoteDebug_EvaluateJavascriptResult.toObject = function toObject(message, options) {
          if (!options)
            options = {};
          var object = {};
          if (options.defaults) {
            object.ret = "";
            object.evaluateId = 0;
          }
          if (message.ret != null && message.hasOwnProperty("ret"))
            object.ret = message.ret;
          if (message.evaluateId != null && message.hasOwnProperty("evaluateId"))
            object.evaluateId = message.evaluateId;
          return object;
        };
        WARemoteDebug_EvaluateJavascriptResult.prototype.toJSON = function toJSON() {
          return this.constructor.toObject(this, $protobuf.util.toJSONOptions);
        };
        return WARemoteDebug_EvaluateJavascriptResult;
      })();
      mmbizwxadevremote.WARemoteDebug_Breakpoint = (function() {
        function WARemoteDebug_Breakpoint(properties) {
          if (properties) {
            for (var keys = Object.keys(properties), i = 0; i < keys.length; ++i)
              if (properties[keys[i]] != null)
                this[keys[i]] = properties[keys[i]];
          }
        }
        WARemoteDebug_Breakpoint.prototype.isHit = false;
        WARemoteDebug_Breakpoint.create = function create(properties) {
          return new WARemoteDebug_Breakpoint(properties);
        };
        WARemoteDebug_Breakpoint.encode = function encode(message, writer) {
          if (!writer)
            writer = $Writer.create();
          if (message.isHit != null && message.hasOwnProperty("isHit"))
            writer.uint32(
              /* id 1, wireType 0 =*/
              8
            ).bool(message.isHit);
          return writer;
        };
        WARemoteDebug_Breakpoint.encodeDelimited = function encodeDelimited(message, writer) {
          return this.encode(message, writer).ldelim();
        };
        WARemoteDebug_Breakpoint.decode = function decode(reader, length) {
          if (!(reader instanceof $Reader))
            reader = $Reader.create(reader);
          var end = length === void 0 ? reader.len : reader.pos + length, message = new $root.mmbizwxadevremote.WARemoteDebug_Breakpoint();
          while (reader.pos < end) {
            var tag = reader.uint32();
            switch (tag >>> 3) {
              case 1:
                message.isHit = reader.bool();
                break;
              default:
                reader.skipType(tag & 7);
                break;
            }
          }
          return message;
        };
        WARemoteDebug_Breakpoint.decodeDelimited = function decodeDelimited(reader) {
          if (!(reader instanceof $Reader))
            reader = new $Reader(reader);
          return this.decode(reader, reader.uint32());
        };
        WARemoteDebug_Breakpoint.verify = function verify(message) {
          if (typeof message !== "object" || message === null)
            return "object expected";
          if (message.isHit != null && message.hasOwnProperty("isHit")) {
            if (typeof message.isHit !== "boolean")
              return "isHit: boolean expected";
          }
          return null;
        };
        WARemoteDebug_Breakpoint.fromObject = function fromObject(object) {
          if (object instanceof $root.mmbizwxadevremote.WARemoteDebug_Breakpoint)
            return object;
          var message = new $root.mmbizwxadevremote.WARemoteDebug_Breakpoint();
          if (object.isHit != null)
            message.isHit = Boolean(object.isHit);
          return message;
        };
        WARemoteDebug_Breakpoint.toObject = function toObject(message, options) {
          if (!options)
            options = {};
          var object = {};
          if (options.defaults)
            object.isHit = false;
          if (message.isHit != null && message.hasOwnProperty("isHit"))
            object.isHit = message.isHit;
          return object;
        };
        WARemoteDebug_Breakpoint.prototype.toJSON = function toJSON() {
          return this.constructor.toObject(this, $protobuf.util.toJSONOptions);
        };
        return WARemoteDebug_Breakpoint;
      })();
      mmbizwxadevremote.WARemoteDebug_Ping = (function() {
        function WARemoteDebug_Ping(properties) {
          if (properties) {
            for (var keys = Object.keys(properties), i = 0; i < keys.length; ++i)
              if (properties[keys[i]] != null)
                this[keys[i]] = properties[keys[i]];
          }
        }
        WARemoteDebug_Ping.prototype.pingId = $util.Long ? $util.Long.fromBits(0, 0, true) : 0;
        WARemoteDebug_Ping.prototype.payload = "";
        WARemoteDebug_Ping.create = function create(properties) {
          return new WARemoteDebug_Ping(properties);
        };
        WARemoteDebug_Ping.encode = function encode(message, writer) {
          if (!writer)
            writer = $Writer.create();
          if (message.pingId != null && message.hasOwnProperty("pingId"))
            writer.uint32(
              /* id 1, wireType 0 =*/
              8
            ).uint64(message.pingId);
          if (message.payload != null && message.hasOwnProperty("payload"))
            writer.uint32(
              /* id 2, wireType 2 =*/
              18
            ).string(message.payload);
          return writer;
        };
        WARemoteDebug_Ping.encodeDelimited = function encodeDelimited(message, writer) {
          return this.encode(message, writer).ldelim();
        };
        WARemoteDebug_Ping.decode = function decode(reader, length) {
          if (!(reader instanceof $Reader))
            reader = $Reader.create(reader);
          var end = length === void 0 ? reader.len : reader.pos + length, message = new $root.mmbizwxadevremote.WARemoteDebug_Ping();
          while (reader.pos < end) {
            var tag = reader.uint32();
            switch (tag >>> 3) {
              case 1:
                message.pingId = reader.uint64();
                break;
              case 2:
                message.payload = reader.string();
                break;
              default:
                reader.skipType(tag & 7);
                break;
            }
          }
          return message;
        };
        WARemoteDebug_Ping.decodeDelimited = function decodeDelimited(reader) {
          if (!(reader instanceof $Reader))
            reader = new $Reader(reader);
          return this.decode(reader, reader.uint32());
        };
        WARemoteDebug_Ping.verify = function verify(message) {
          if (typeof message !== "object" || message === null)
            return "object expected";
          if (message.pingId != null && message.hasOwnProperty("pingId")) {
            if (!$util.isInteger(message.pingId) && !(message.pingId && $util.isInteger(message.pingId.low) && $util.isInteger(message.pingId.high)))
              return "pingId: integer|Long expected";
          }
          if (message.payload != null && message.hasOwnProperty("payload")) {
            if (!$util.isString(message.payload))
              return "payload: string expected";
          }
          return null;
        };
        WARemoteDebug_Ping.fromObject = function fromObject(object) {
          if (object instanceof $root.mmbizwxadevremote.WARemoteDebug_Ping)
            return object;
          var message = new $root.mmbizwxadevremote.WARemoteDebug_Ping();
          if (object.pingId != null) {
            if ($util.Long)
              (message.pingId = $util.Long.fromValue(object.pingId)).unsigned = true;
            else if (typeof object.pingId === "string")
              message.pingId = parseInt(object.pingId, 10);
            else if (typeof object.pingId === "number")
              message.pingId = object.pingId;
            else if (typeof object.pingId === "object")
              message.pingId = new $util.LongBits(object.pingId.low >>> 0, object.pingId.high >>> 0).toNumber(true);
          }
          if (object.payload != null)
            message.payload = String(object.payload);
          return message;
        };
        WARemoteDebug_Ping.toObject = function toObject(message, options) {
          if (!options)
            options = {};
          var object = {};
          if (options.defaults) {
            if ($util.Long) {
              var long = new $util.Long(0, 0, true);
              object.pingId = options.longs === String ? long.toString() : options.longs === Number ? long.toNumber() : long;
            } else
              object.pingId = options.longs === String ? "0" : 0;
            object.payload = "";
          }
          if (message.pingId != null && message.hasOwnProperty("pingId"))
            if (typeof message.pingId === "number")
              object.pingId = options.longs === String ? String(message.pingId) : message.pingId;
            else
              object.pingId = options.longs === String ? $util.Long.prototype.toString.call(message.pingId) : options.longs === Number ? new $util.LongBits(message.pingId.low >>> 0, message.pingId.high >>> 0).toNumber(true) : message.pingId;
          if (message.payload != null && message.hasOwnProperty("payload"))
            object.payload = message.payload;
          return object;
        };
        WARemoteDebug_Ping.prototype.toJSON = function toJSON() {
          return this.constructor.toObject(this, $protobuf.util.toJSONOptions);
        };
        return WARemoteDebug_Ping;
      })();
      mmbizwxadevremote.WARemoteDebug_Pong = (function() {
        function WARemoteDebug_Pong(properties) {
          if (properties) {
            for (var keys = Object.keys(properties), i = 0; i < keys.length; ++i)
              if (properties[keys[i]] != null)
                this[keys[i]] = properties[keys[i]];
          }
        }
        WARemoteDebug_Pong.prototype.pingId = $util.Long ? $util.Long.fromBits(0, 0, true) : 0;
        WARemoteDebug_Pong.prototype.networkType = 0;
        WARemoteDebug_Pong.prototype.payload = "";
        WARemoteDebug_Pong.create = function create(properties) {
          return new WARemoteDebug_Pong(properties);
        };
        WARemoteDebug_Pong.encode = function encode(message, writer) {
          if (!writer)
            writer = $Writer.create();
          if (message.pingId != null && message.hasOwnProperty("pingId"))
            writer.uint32(
              /* id 1, wireType 0 =*/
              8
            ).uint64(message.pingId);
          if (message.networkType != null && message.hasOwnProperty("networkType"))
            writer.uint32(
              /* id 2, wireType 0 =*/
              16
            ).uint32(message.networkType);
          if (message.payload != null && message.hasOwnProperty("payload"))
            writer.uint32(
              /* id 3, wireType 2 =*/
              26
            ).string(message.payload);
          return writer;
        };
        WARemoteDebug_Pong.encodeDelimited = function encodeDelimited(message, writer) {
          return this.encode(message, writer).ldelim();
        };
        WARemoteDebug_Pong.decode = function decode(reader, length) {
          if (!(reader instanceof $Reader))
            reader = $Reader.create(reader);
          var end = length === void 0 ? reader.len : reader.pos + length, message = new $root.mmbizwxadevremote.WARemoteDebug_Pong();
          while (reader.pos < end) {
            var tag = reader.uint32();
            switch (tag >>> 3) {
              case 1:
                message.pingId = reader.uint64();
                break;
              case 2:
                message.networkType = reader.uint32();
                break;
              case 3:
                message.payload = reader.string();
                break;
              default:
                reader.skipType(tag & 7);
                break;
            }
          }
          return message;
        };
        WARemoteDebug_Pong.decodeDelimited = function decodeDelimited(reader) {
          if (!(reader instanceof $Reader))
            reader = new $Reader(reader);
          return this.decode(reader, reader.uint32());
        };
        WARemoteDebug_Pong.verify = function verify(message) {
          if (typeof message !== "object" || message === null)
            return "object expected";
          if (message.pingId != null && message.hasOwnProperty("pingId")) {
            if (!$util.isInteger(message.pingId) && !(message.pingId && $util.isInteger(message.pingId.low) && $util.isInteger(message.pingId.high)))
              return "pingId: integer|Long expected";
          }
          if (message.networkType != null && message.hasOwnProperty("networkType")) {
            if (!$util.isInteger(message.networkType))
              return "networkType: integer expected";
          }
          if (message.payload != null && message.hasOwnProperty("payload")) {
            if (!$util.isString(message.payload))
              return "payload: string expected";
          }
          return null;
        };
        WARemoteDebug_Pong.fromObject = function fromObject(object) {
          if (object instanceof $root.mmbizwxadevremote.WARemoteDebug_Pong)
            return object;
          var message = new $root.mmbizwxadevremote.WARemoteDebug_Pong();
          if (object.pingId != null) {
            if ($util.Long)
              (message.pingId = $util.Long.fromValue(object.pingId)).unsigned = true;
            else if (typeof object.pingId === "string")
              message.pingId = parseInt(object.pingId, 10);
            else if (typeof object.pingId === "number")
              message.pingId = object.pingId;
            else if (typeof object.pingId === "object")
              message.pingId = new $util.LongBits(object.pingId.low >>> 0, object.pingId.high >>> 0).toNumber(true);
          }
          if (object.networkType != null)
            message.networkType = object.networkType >>> 0;
          if (object.payload != null)
            message.payload = String(object.payload);
          return message;
        };
        WARemoteDebug_Pong.toObject = function toObject(message, options) {
          if (!options)
            options = {};
          var object = {};
          if (options.defaults) {
            if ($util.Long) {
              var long = new $util.Long(0, 0, true);
              object.pingId = options.longs === String ? long.toString() : options.longs === Number ? long.toNumber() : long;
            } else
              object.pingId = options.longs === String ? "0" : 0;
            object.networkType = 0;
            object.payload = "";
          }
          if (message.pingId != null && message.hasOwnProperty("pingId"))
            if (typeof message.pingId === "number")
              object.pingId = options.longs === String ? String(message.pingId) : message.pingId;
            else
              object.pingId = options.longs === String ? $util.Long.prototype.toString.call(message.pingId) : options.longs === Number ? new $util.LongBits(message.pingId.low >>> 0, message.pingId.high >>> 0).toNumber(true) : message.pingId;
          if (message.networkType != null && message.hasOwnProperty("networkType"))
            object.networkType = message.networkType;
          if (message.payload != null && message.hasOwnProperty("payload"))
            object.payload = message.payload;
          return object;
        };
        WARemoteDebug_Pong.prototype.toJSON = function toJSON() {
          return this.constructor.toObject(this, $protobuf.util.toJSONOptions);
        };
        return WARemoteDebug_Pong;
      })();
      mmbizwxadevremote.WARemoteDebug_DomOp = (function() {
        function WARemoteDebug_DomOp(properties) {
          if (properties) {
            for (var keys = Object.keys(properties), i = 0; i < keys.length; ++i)
              if (properties[keys[i]] != null)
                this[keys[i]] = properties[keys[i]];
          }
        }
        WARemoteDebug_DomOp.prototype.params = "";
        WARemoteDebug_DomOp.prototype.webviewId = 0;
        WARemoteDebug_DomOp.create = function create(properties) {
          return new WARemoteDebug_DomOp(properties);
        };
        WARemoteDebug_DomOp.encode = function encode(message, writer) {
          if (!writer)
            writer = $Writer.create();
          if (message.params != null && message.hasOwnProperty("params"))
            writer.uint32(
              /* id 1, wireType 2 =*/
              10
            ).string(message.params);
          if (message.webviewId != null && message.hasOwnProperty("webviewId"))
            writer.uint32(
              /* id 2, wireType 0 =*/
              16
            ).uint32(message.webviewId);
          return writer;
        };
        WARemoteDebug_DomOp.encodeDelimited = function encodeDelimited(message, writer) {
          return this.encode(message, writer).ldelim();
        };
        WARemoteDebug_DomOp.decode = function decode(reader, length) {
          if (!(reader instanceof $Reader))
            reader = $Reader.create(reader);
          var end = length === void 0 ? reader.len : reader.pos + length, message = new $root.mmbizwxadevremote.WARemoteDebug_DomOp();
          while (reader.pos < end) {
            var tag = reader.uint32();
            switch (tag >>> 3) {
              case 1:
                message.params = reader.string();
                break;
              case 2:
                message.webviewId = reader.uint32();
                break;
              default:
                reader.skipType(tag & 7);
                break;
            }
          }
          return message;
        };
        WARemoteDebug_DomOp.decodeDelimited = function decodeDelimited(reader) {
          if (!(reader instanceof $Reader))
            reader = new $Reader(reader);
          return this.decode(reader, reader.uint32());
        };
        WARemoteDebug_DomOp.verify = function verify(message) {
          if (typeof message !== "object" || message === null)
            return "object expected";
          if (message.params != null && message.hasOwnProperty("params")) {
            if (!$util.isString(message.params))
              return "params: string expected";
          }
          if (message.webviewId != null && message.hasOwnProperty("webviewId")) {
            if (!$util.isInteger(message.webviewId))
              return "webviewId: integer expected";
          }
          return null;
        };
        WARemoteDebug_DomOp.fromObject = function fromObject(object) {
          if (object instanceof $root.mmbizwxadevremote.WARemoteDebug_DomOp)
            return object;
          var message = new $root.mmbizwxadevremote.WARemoteDebug_DomOp();
          if (object.params != null)
            message.params = String(object.params);
          if (object.webviewId != null)
            message.webviewId = object.webviewId >>> 0;
          return message;
        };
        WARemoteDebug_DomOp.toObject = function toObject(message, options) {
          if (!options)
            options = {};
          var object = {};
          if (options.defaults) {
            object.params = "";
            object.webviewId = 0;
          }
          if (message.params != null && message.hasOwnProperty("params"))
            object.params = message.params;
          if (message.webviewId != null && message.hasOwnProperty("webviewId"))
            object.webviewId = message.webviewId;
          return object;
        };
        WARemoteDebug_DomOp.prototype.toJSON = function toJSON() {
          return this.constructor.toObject(this, $protobuf.util.toJSONOptions);
        };
        return WARemoteDebug_DomOp;
      })();
      mmbizwxadevremote.WARemoteDebug_DomEvent = (function() {
        function WARemoteDebug_DomEvent(properties) {
          if (properties) {
            for (var keys = Object.keys(properties), i = 0; i < keys.length; ++i)
              if (properties[keys[i]] != null)
                this[keys[i]] = properties[keys[i]];
          }
        }
        WARemoteDebug_DomEvent.prototype.params = "";
        WARemoteDebug_DomEvent.prototype.webviewId = 0;
        WARemoteDebug_DomEvent.create = function create(properties) {
          return new WARemoteDebug_DomEvent(properties);
        };
        WARemoteDebug_DomEvent.encode = function encode(message, writer) {
          if (!writer)
            writer = $Writer.create();
          if (message.params != null && message.hasOwnProperty("params"))
            writer.uint32(
              /* id 1, wireType 2 =*/
              10
            ).string(message.params);
          if (message.webviewId != null && message.hasOwnProperty("webviewId"))
            writer.uint32(
              /* id 2, wireType 0 =*/
              16
            ).uint32(message.webviewId);
          return writer;
        };
        WARemoteDebug_DomEvent.encodeDelimited = function encodeDelimited(message, writer) {
          return this.encode(message, writer).ldelim();
        };
        WARemoteDebug_DomEvent.decode = function decode(reader, length) {
          if (!(reader instanceof $Reader))
            reader = $Reader.create(reader);
          var end = length === void 0 ? reader.len : reader.pos + length, message = new $root.mmbizwxadevremote.WARemoteDebug_DomEvent();
          while (reader.pos < end) {
            var tag = reader.uint32();
            switch (tag >>> 3) {
              case 1:
                message.params = reader.string();
                break;
              case 2:
                message.webviewId = reader.uint32();
                break;
              default:
                reader.skipType(tag & 7);
                break;
            }
          }
          return message;
        };
        WARemoteDebug_DomEvent.decodeDelimited = function decodeDelimited(reader) {
          if (!(reader instanceof $Reader))
            reader = new $Reader(reader);
          return this.decode(reader, reader.uint32());
        };
        WARemoteDebug_DomEvent.verify = function verify(message) {
          if (typeof message !== "object" || message === null)
            return "object expected";
          if (message.params != null && message.hasOwnProperty("params")) {
            if (!$util.isString(message.params))
              return "params: string expected";
          }
          if (message.webviewId != null && message.hasOwnProperty("webviewId")) {
            if (!$util.isInteger(message.webviewId))
              return "webviewId: integer expected";
          }
          return null;
        };
        WARemoteDebug_DomEvent.fromObject = function fromObject(object) {
          if (object instanceof $root.mmbizwxadevremote.WARemoteDebug_DomEvent)
            return object;
          var message = new $root.mmbizwxadevremote.WARemoteDebug_DomEvent();
          if (object.params != null)
            message.params = String(object.params);
          if (object.webviewId != null)
            message.webviewId = object.webviewId >>> 0;
          return message;
        };
        WARemoteDebug_DomEvent.toObject = function toObject(message, options) {
          if (!options)
            options = {};
          var object = {};
          if (options.defaults) {
            object.params = "";
            object.webviewId = 0;
          }
          if (message.params != null && message.hasOwnProperty("params"))
            object.params = message.params;
          if (message.webviewId != null && message.hasOwnProperty("webviewId"))
            object.webviewId = message.webviewId;
          return object;
        };
        WARemoteDebug_DomEvent.prototype.toJSON = function toJSON() {
          return this.constructor.toObject(this, $protobuf.util.toJSONOptions);
        };
        return WARemoteDebug_DomEvent;
      })();
      mmbizwxadevremote.WARemoteDebug_NetworkDebugAPI = (function() {
        function WARemoteDebug_NetworkDebugAPI(properties) {
          if (properties) {
            for (var keys = Object.keys(properties), i = 0; i < keys.length; ++i)
              if (properties[keys[i]] != null)
                this[keys[i]] = properties[keys[i]];
          }
        }
        WARemoteDebug_NetworkDebugAPI.prototype.apiName = "";
        WARemoteDebug_NetworkDebugAPI.prototype.taskId = "";
        WARemoteDebug_NetworkDebugAPI.prototype.requestHeaders = "";
        WARemoteDebug_NetworkDebugAPI.prototype.timestamp = $util.Long ? $util.Long.fromBits(0, 0, true) : 0;
        WARemoteDebug_NetworkDebugAPI.create = function create(properties) {
          return new WARemoteDebug_NetworkDebugAPI(properties);
        };
        WARemoteDebug_NetworkDebugAPI.encode = function encode(message, writer) {
          if (!writer)
            writer = $Writer.create();
          if (message.apiName != null && message.hasOwnProperty("apiName"))
            writer.uint32(
              /* id 1, wireType 2 =*/
              10
            ).string(message.apiName);
          if (message.taskId != null && message.hasOwnProperty("taskId"))
            writer.uint32(
              /* id 2, wireType 2 =*/
              18
            ).string(message.taskId);
          if (message.requestHeaders != null && message.hasOwnProperty("requestHeaders"))
            writer.uint32(
              /* id 3, wireType 2 =*/
              26
            ).string(message.requestHeaders);
          if (message.timestamp != null && message.hasOwnProperty("timestamp"))
            writer.uint32(
              /* id 4, wireType 0 =*/
              32
            ).uint64(message.timestamp);
          return writer;
        };
        WARemoteDebug_NetworkDebugAPI.encodeDelimited = function encodeDelimited(message, writer) {
          return this.encode(message, writer).ldelim();
        };
        WARemoteDebug_NetworkDebugAPI.decode = function decode(reader, length) {
          if (!(reader instanceof $Reader))
            reader = $Reader.create(reader);
          var end = length === void 0 ? reader.len : reader.pos + length, message = new $root.mmbizwxadevremote.WARemoteDebug_NetworkDebugAPI();
          while (reader.pos < end) {
            var tag = reader.uint32();
            switch (tag >>> 3) {
              case 1:
                message.apiName = reader.string();
                break;
              case 2:
                message.taskId = reader.string();
                break;
              case 3:
                message.requestHeaders = reader.string();
                break;
              case 4:
                message.timestamp = reader.uint64();
                break;
              default:
                reader.skipType(tag & 7);
                break;
            }
          }
          return message;
        };
        WARemoteDebug_NetworkDebugAPI.decodeDelimited = function decodeDelimited(reader) {
          if (!(reader instanceof $Reader))
            reader = new $Reader(reader);
          return this.decode(reader, reader.uint32());
        };
        WARemoteDebug_NetworkDebugAPI.verify = function verify(message) {
          if (typeof message !== "object" || message === null)
            return "object expected";
          if (message.apiName != null && message.hasOwnProperty("apiName")) {
            if (!$util.isString(message.apiName))
              return "apiName: string expected";
          }
          if (message.taskId != null && message.hasOwnProperty("taskId")) {
            if (!$util.isString(message.taskId))
              return "taskId: string expected";
          }
          if (message.requestHeaders != null && message.hasOwnProperty("requestHeaders")) {
            if (!$util.isString(message.requestHeaders))
              return "requestHeaders: string expected";
          }
          if (message.timestamp != null && message.hasOwnProperty("timestamp")) {
            if (!$util.isInteger(message.timestamp) && !(message.timestamp && $util.isInteger(message.timestamp.low) && $util.isInteger(message.timestamp.high)))
              return "timestamp: integer|Long expected";
          }
          return null;
        };
        WARemoteDebug_NetworkDebugAPI.fromObject = function fromObject(object) {
          if (object instanceof $root.mmbizwxadevremote.WARemoteDebug_NetworkDebugAPI)
            return object;
          var message = new $root.mmbizwxadevremote.WARemoteDebug_NetworkDebugAPI();
          if (object.apiName != null)
            message.apiName = String(object.apiName);
          if (object.taskId != null)
            message.taskId = String(object.taskId);
          if (object.requestHeaders != null)
            message.requestHeaders = String(object.requestHeaders);
          if (object.timestamp != null) {
            if ($util.Long)
              (message.timestamp = $util.Long.fromValue(object.timestamp)).unsigned = true;
            else if (typeof object.timestamp === "string")
              message.timestamp = parseInt(object.timestamp, 10);
            else if (typeof object.timestamp === "number")
              message.timestamp = object.timestamp;
            else if (typeof object.timestamp === "object")
              message.timestamp = new $util.LongBits(object.timestamp.low >>> 0, object.timestamp.high >>> 0).toNumber(true);
          }
          return message;
        };
        WARemoteDebug_NetworkDebugAPI.toObject = function toObject(message, options) {
          if (!options)
            options = {};
          var object = {};
          if (options.defaults) {
            object.apiName = "";
            object.taskId = "";
            object.requestHeaders = "";
            if ($util.Long) {
              var long = new $util.Long(0, 0, true);
              object.timestamp = options.longs === String ? long.toString() : options.longs === Number ? long.toNumber() : long;
            } else
              object.timestamp = options.longs === String ? "0" : 0;
          }
          if (message.apiName != null && message.hasOwnProperty("apiName"))
            object.apiName = message.apiName;
          if (message.taskId != null && message.hasOwnProperty("taskId"))
            object.taskId = message.taskId;
          if (message.requestHeaders != null && message.hasOwnProperty("requestHeaders"))
            object.requestHeaders = message.requestHeaders;
          if (message.timestamp != null && message.hasOwnProperty("timestamp"))
            if (typeof message.timestamp === "number")
              object.timestamp = options.longs === String ? String(message.timestamp) : message.timestamp;
            else
              object.timestamp = options.longs === String ? $util.Long.prototype.toString.call(message.timestamp) : options.longs === Number ? new $util.LongBits(message.timestamp.low >>> 0, message.timestamp.high >>> 0).toNumber(true) : message.timestamp;
          return object;
        };
        WARemoteDebug_NetworkDebugAPI.prototype.toJSON = function toJSON() {
          return this.constructor.toObject(this, $protobuf.util.toJSONOptions);
        };
        return WARemoteDebug_NetworkDebugAPI;
      })();
      mmbizwxadevremote.WARemoteDebug_ChromeDevtools = (function() {
        function WARemoteDebug_ChromeDevtools(properties) {
          if (properties) {
            for (var keys = Object.keys(properties), i = 0; i < keys.length; ++i)
              if (properties[keys[i]] != null)
                this[keys[i]] = properties[keys[i]];
          }
        }
        WARemoteDebug_ChromeDevtools.prototype.opId = $util.Long ? $util.Long.fromBits(0, 0, true) : 0;
        WARemoteDebug_ChromeDevtools.prototype.payload = "";
        WARemoteDebug_ChromeDevtools.prototype.jscontextId = "";
        WARemoteDebug_ChromeDevtools.create = function create(properties) {
          return new WARemoteDebug_ChromeDevtools(properties);
        };
        WARemoteDebug_ChromeDevtools.encode = function encode(message, writer) {
          if (!writer)
            writer = $Writer.create();
          if (message.opId != null && message.hasOwnProperty("opId"))
            writer.uint32(
              /* id 1, wireType 0 =*/
              8
            ).uint64(message.opId);
          if (message.payload != null && message.hasOwnProperty("payload"))
            writer.uint32(
              /* id 2, wireType 2 =*/
              18
            ).string(message.payload);
          if (message.jscontextId != null && message.hasOwnProperty("jscontextId"))
            writer.uint32(
              /* id 3, wireType 2 =*/
              26
            ).string(message.jscontextId);
          return writer;
        };
        WARemoteDebug_ChromeDevtools.encodeDelimited = function encodeDelimited(message, writer) {
          return this.encode(message, writer).ldelim();
        };
        WARemoteDebug_ChromeDevtools.decode = function decode(reader, length) {
          if (!(reader instanceof $Reader))
            reader = $Reader.create(reader);
          var end = length === void 0 ? reader.len : reader.pos + length, message = new $root.mmbizwxadevremote.WARemoteDebug_ChromeDevtools();
          while (reader.pos < end) {
            var tag = reader.uint32();
            switch (tag >>> 3) {
              case 1:
                message.opId = reader.uint64();
                break;
              case 2:
                message.payload = reader.string();
                break;
              case 3:
                message.jscontextId = reader.string();
                break;
              default:
                reader.skipType(tag & 7);
                break;
            }
          }
          return message;
        };
        WARemoteDebug_ChromeDevtools.decodeDelimited = function decodeDelimited(reader) {
          if (!(reader instanceof $Reader))
            reader = new $Reader(reader);
          return this.decode(reader, reader.uint32());
        };
        WARemoteDebug_ChromeDevtools.verify = function verify(message) {
          if (typeof message !== "object" || message === null)
            return "object expected";
          if (message.opId != null && message.hasOwnProperty("opId")) {
            if (!$util.isInteger(message.opId) && !(message.opId && $util.isInteger(message.opId.low) && $util.isInteger(message.opId.high)))
              return "opId: integer|Long expected";
          }
          if (message.payload != null && message.hasOwnProperty("payload")) {
            if (!$util.isString(message.payload))
              return "payload: string expected";
          }
          if (message.jscontextId != null && message.hasOwnProperty("jscontextId")) {
            if (!$util.isString(message.jscontextId))
              return "jscontextId: string expected";
          }
          return null;
        };
        WARemoteDebug_ChromeDevtools.fromObject = function fromObject(object) {
          if (object instanceof $root.mmbizwxadevremote.WARemoteDebug_ChromeDevtools)
            return object;
          var message = new $root.mmbizwxadevremote.WARemoteDebug_ChromeDevtools();
          if (object.opId != null) {
            if ($util.Long)
              (message.opId = $util.Long.fromValue(object.opId)).unsigned = true;
            else if (typeof object.opId === "string")
              message.opId = parseInt(object.opId, 10);
            else if (typeof object.opId === "number")
              message.opId = object.opId;
            else if (typeof object.opId === "object")
              message.opId = new $util.LongBits(object.opId.low >>> 0, object.opId.high >>> 0).toNumber(true);
          }
          if (object.payload != null)
            message.payload = String(object.payload);
          if (object.jscontextId != null)
            message.jscontextId = String(object.jscontextId);
          return message;
        };
        WARemoteDebug_ChromeDevtools.toObject = function toObject(message, options) {
          if (!options)
            options = {};
          var object = {};
          if (options.defaults) {
            if ($util.Long) {
              var long = new $util.Long(0, 0, true);
              object.opId = options.longs === String ? long.toString() : options.longs === Number ? long.toNumber() : long;
            } else
              object.opId = options.longs === String ? "0" : 0;
            object.payload = "";
            object.jscontextId = "";
          }
          if (message.opId != null && message.hasOwnProperty("opId"))
            if (typeof message.opId === "number")
              object.opId = options.longs === String ? String(message.opId) : message.opId;
            else
              object.opId = options.longs === String ? $util.Long.prototype.toString.call(message.opId) : options.longs === Number ? new $util.LongBits(message.opId.low >>> 0, message.opId.high >>> 0).toNumber(true) : message.opId;
          if (message.payload != null && message.hasOwnProperty("payload"))
            object.payload = message.payload;
          if (message.jscontextId != null && message.hasOwnProperty("jscontextId"))
            object.jscontextId = message.jscontextId;
          return object;
        };
        WARemoteDebug_ChromeDevtools.prototype.toJSON = function toJSON() {
          return this.constructor.toObject(this, $protobuf.util.toJSONOptions);
        };
        return WARemoteDebug_ChromeDevtools;
      })();
      mmbizwxadevremote.WARemoteDebug_ChromeDevtoolsResult = (function() {
        function WARemoteDebug_ChromeDevtoolsResult(properties) {
          if (properties) {
            for (var keys = Object.keys(properties), i = 0; i < keys.length; ++i)
              if (properties[keys[i]] != null)
                this[keys[i]] = properties[keys[i]];
          }
        }
        WARemoteDebug_ChromeDevtoolsResult.prototype.opId = $util.Long ? $util.Long.fromBits(0, 0, true) : 0;
        WARemoteDebug_ChromeDevtoolsResult.prototype.payload = "";
        WARemoteDebug_ChromeDevtoolsResult.prototype.jscontextId = "";
        WARemoteDebug_ChromeDevtoolsResult.create = function create(properties) {
          return new WARemoteDebug_ChromeDevtoolsResult(properties);
        };
        WARemoteDebug_ChromeDevtoolsResult.encode = function encode(message, writer) {
          if (!writer)
            writer = $Writer.create();
          if (message.opId != null && message.hasOwnProperty("opId"))
            writer.uint32(
              /* id 1, wireType 0 =*/
              8
            ).uint64(message.opId);
          if (message.payload != null && message.hasOwnProperty("payload"))
            writer.uint32(
              /* id 2, wireType 2 =*/
              18
            ).string(message.payload);
          if (message.jscontextId != null && message.hasOwnProperty("jscontextId"))
            writer.uint32(
              /* id 3, wireType 2 =*/
              26
            ).string(message.jscontextId);
          return writer;
        };
        WARemoteDebug_ChromeDevtoolsResult.encodeDelimited = function encodeDelimited(message, writer) {
          return this.encode(message, writer).ldelim();
        };
        WARemoteDebug_ChromeDevtoolsResult.decode = function decode(reader, length) {
          if (!(reader instanceof $Reader))
            reader = $Reader.create(reader);
          var end = length === void 0 ? reader.len : reader.pos + length, message = new $root.mmbizwxadevremote.WARemoteDebug_ChromeDevtoolsResult();
          while (reader.pos < end) {
            var tag = reader.uint32();
            switch (tag >>> 3) {
              case 1:
                message.opId = reader.uint64();
                break;
              case 2:
                message.payload = reader.string();
                break;
              case 3:
                message.jscontextId = reader.string();
                break;
              default:
                reader.skipType(tag & 7);
                break;
            }
          }
          return message;
        };
        WARemoteDebug_ChromeDevtoolsResult.decodeDelimited = function decodeDelimited(reader) {
          if (!(reader instanceof $Reader))
            reader = new $Reader(reader);
          return this.decode(reader, reader.uint32());
        };
        WARemoteDebug_ChromeDevtoolsResult.verify = function verify(message) {
          if (typeof message !== "object" || message === null)
            return "object expected";
          if (message.opId != null && message.hasOwnProperty("opId")) {
            if (!$util.isInteger(message.opId) && !(message.opId && $util.isInteger(message.opId.low) && $util.isInteger(message.opId.high)))
              return "opId: integer|Long expected";
          }
          if (message.payload != null && message.hasOwnProperty("payload")) {
            if (!$util.isString(message.payload))
              return "payload: string expected";
          }
          if (message.jscontextId != null && message.hasOwnProperty("jscontextId")) {
            if (!$util.isString(message.jscontextId))
              return "jscontextId: string expected";
          }
          return null;
        };
        WARemoteDebug_ChromeDevtoolsResult.fromObject = function fromObject(object) {
          if (object instanceof $root.mmbizwxadevremote.WARemoteDebug_ChromeDevtoolsResult)
            return object;
          var message = new $root.mmbizwxadevremote.WARemoteDebug_ChromeDevtoolsResult();
          if (object.opId != null) {
            if ($util.Long)
              (message.opId = $util.Long.fromValue(object.opId)).unsigned = true;
            else if (typeof object.opId === "string")
              message.opId = parseInt(object.opId, 10);
            else if (typeof object.opId === "number")
              message.opId = object.opId;
            else if (typeof object.opId === "object")
              message.opId = new $util.LongBits(object.opId.low >>> 0, object.opId.high >>> 0).toNumber(true);
          }
          if (object.payload != null)
            message.payload = String(object.payload);
          if (object.jscontextId != null)
            message.jscontextId = String(object.jscontextId);
          return message;
        };
        WARemoteDebug_ChromeDevtoolsResult.toObject = function toObject(message, options) {
          if (!options)
            options = {};
          var object = {};
          if (options.defaults) {
            if ($util.Long) {
              var long = new $util.Long(0, 0, true);
              object.opId = options.longs === String ? long.toString() : options.longs === Number ? long.toNumber() : long;
            } else
              object.opId = options.longs === String ? "0" : 0;
            object.payload = "";
            object.jscontextId = "";
          }
          if (message.opId != null && message.hasOwnProperty("opId"))
            if (typeof message.opId === "number")
              object.opId = options.longs === String ? String(message.opId) : message.opId;
            else
              object.opId = options.longs === String ? $util.Long.prototype.toString.call(message.opId) : options.longs === Number ? new $util.LongBits(message.opId.low >>> 0, message.opId.high >>> 0).toNumber(true) : message.opId;
          if (message.payload != null && message.hasOwnProperty("payload"))
            object.payload = message.payload;
          if (message.jscontextId != null && message.hasOwnProperty("jscontextId"))
            object.jscontextId = message.jscontextId;
          return object;
        };
        WARemoteDebug_ChromeDevtoolsResult.prototype.toJSON = function toJSON() {
          return this.constructor.toObject(this, $protobuf.util.toJSONOptions);
        };
        return WARemoteDebug_ChromeDevtoolsResult;
      })();
      mmbizwxadevremote.WARemoteDebug_AddJsContext = (function() {
        function WARemoteDebug_AddJsContext(properties) {
          if (properties) {
            for (var keys = Object.keys(properties), i = 0; i < keys.length; ++i)
              if (properties[keys[i]] != null)
                this[keys[i]] = properties[keys[i]];
          }
        }
        WARemoteDebug_AddJsContext.prototype.jscontextId = "";
        WARemoteDebug_AddJsContext.prototype.jscontextName = "";
        WARemoteDebug_AddJsContext.create = function create(properties) {
          return new WARemoteDebug_AddJsContext(properties);
        };
        WARemoteDebug_AddJsContext.encode = function encode(message, writer) {
          if (!writer)
            writer = $Writer.create();
          if (message.jscontextId != null && message.hasOwnProperty("jscontextId"))
            writer.uint32(
              /* id 1, wireType 2 =*/
              10
            ).string(message.jscontextId);
          if (message.jscontextName != null && message.hasOwnProperty("jscontextName"))
            writer.uint32(
              /* id 2, wireType 2 =*/
              18
            ).string(message.jscontextName);
          return writer;
        };
        WARemoteDebug_AddJsContext.encodeDelimited = function encodeDelimited(message, writer) {
          return this.encode(message, writer).ldelim();
        };
        WARemoteDebug_AddJsContext.decode = function decode(reader, length) {
          if (!(reader instanceof $Reader))
            reader = $Reader.create(reader);
          var end = length === void 0 ? reader.len : reader.pos + length, message = new $root.mmbizwxadevremote.WARemoteDebug_AddJsContext();
          while (reader.pos < end) {
            var tag = reader.uint32();
            switch (tag >>> 3) {
              case 1:
                message.jscontextId = reader.string();
                break;
              case 2:
                message.jscontextName = reader.string();
                break;
              default:
                reader.skipType(tag & 7);
                break;
            }
          }
          return message;
        };
        WARemoteDebug_AddJsContext.decodeDelimited = function decodeDelimited(reader) {
          if (!(reader instanceof $Reader))
            reader = new $Reader(reader);
          return this.decode(reader, reader.uint32());
        };
        WARemoteDebug_AddJsContext.verify = function verify(message) {
          if (typeof message !== "object" || message === null)
            return "object expected";
          if (message.jscontextId != null && message.hasOwnProperty("jscontextId")) {
            if (!$util.isString(message.jscontextId))
              return "jscontextId: string expected";
          }
          if (message.jscontextName != null && message.hasOwnProperty("jscontextName")) {
            if (!$util.isString(message.jscontextName))
              return "jscontextName: string expected";
          }
          return null;
        };
        WARemoteDebug_AddJsContext.fromObject = function fromObject(object) {
          if (object instanceof $root.mmbizwxadevremote.WARemoteDebug_AddJsContext)
            return object;
          var message = new $root.mmbizwxadevremote.WARemoteDebug_AddJsContext();
          if (object.jscontextId != null)
            message.jscontextId = String(object.jscontextId);
          if (object.jscontextName != null)
            message.jscontextName = String(object.jscontextName);
          return message;
        };
        WARemoteDebug_AddJsContext.toObject = function toObject(message, options) {
          if (!options)
            options = {};
          var object = {};
          if (options.defaults) {
            object.jscontextId = "";
            object.jscontextName = "";
          }
          if (message.jscontextId != null && message.hasOwnProperty("jscontextId"))
            object.jscontextId = message.jscontextId;
          if (message.jscontextName != null && message.hasOwnProperty("jscontextName"))
            object.jscontextName = message.jscontextName;
          return object;
        };
        WARemoteDebug_AddJsContext.prototype.toJSON = function toJSON() {
          return this.constructor.toObject(this, $protobuf.util.toJSONOptions);
        };
        return WARemoteDebug_AddJsContext;
      })();
      mmbizwxadevremote.WARemoteDebug_RemoveJsContext = (function() {
        function WARemoteDebug_RemoveJsContext(properties) {
          if (properties) {
            for (var keys = Object.keys(properties), i = 0; i < keys.length; ++i)
              if (properties[keys[i]] != null)
                this[keys[i]] = properties[keys[i]];
          }
        }
        WARemoteDebug_RemoveJsContext.prototype.jscontextId = "";
        WARemoteDebug_RemoveJsContext.create = function create(properties) {
          return new WARemoteDebug_RemoveJsContext(properties);
        };
        WARemoteDebug_RemoveJsContext.encode = function encode(message, writer) {
          if (!writer)
            writer = $Writer.create();
          if (message.jscontextId != null && message.hasOwnProperty("jscontextId"))
            writer.uint32(
              /* id 1, wireType 2 =*/
              10
            ).string(message.jscontextId);
          return writer;
        };
        WARemoteDebug_RemoveJsContext.encodeDelimited = function encodeDelimited(message, writer) {
          return this.encode(message, writer).ldelim();
        };
        WARemoteDebug_RemoveJsContext.decode = function decode(reader, length) {
          if (!(reader instanceof $Reader))
            reader = $Reader.create(reader);
          var end = length === void 0 ? reader.len : reader.pos + length, message = new $root.mmbizwxadevremote.WARemoteDebug_RemoveJsContext();
          while (reader.pos < end) {
            var tag = reader.uint32();
            switch (tag >>> 3) {
              case 1:
                message.jscontextId = reader.string();
                break;
              default:
                reader.skipType(tag & 7);
                break;
            }
          }
          return message;
        };
        WARemoteDebug_RemoveJsContext.decodeDelimited = function decodeDelimited(reader) {
          if (!(reader instanceof $Reader))
            reader = new $Reader(reader);
          return this.decode(reader, reader.uint32());
        };
        WARemoteDebug_RemoveJsContext.verify = function verify(message) {
          if (typeof message !== "object" || message === null)
            return "object expected";
          if (message.jscontextId != null && message.hasOwnProperty("jscontextId")) {
            if (!$util.isString(message.jscontextId))
              return "jscontextId: string expected";
          }
          return null;
        };
        WARemoteDebug_RemoveJsContext.fromObject = function fromObject(object) {
          if (object instanceof $root.mmbizwxadevremote.WARemoteDebug_RemoveJsContext)
            return object;
          var message = new $root.mmbizwxadevremote.WARemoteDebug_RemoveJsContext();
          if (object.jscontextId != null)
            message.jscontextId = String(object.jscontextId);
          return message;
        };
        WARemoteDebug_RemoveJsContext.toObject = function toObject(message, options) {
          if (!options)
            options = {};
          var object = {};
          if (options.defaults)
            object.jscontextId = "";
          if (message.jscontextId != null && message.hasOwnProperty("jscontextId"))
            object.jscontextId = message.jscontextId;
          return object;
        };
        WARemoteDebug_RemoveJsContext.prototype.toJSON = function toJSON() {
          return this.constructor.toObject(this, $protobuf.util.toJSONOptions);
        };
        return WARemoteDebug_RemoveJsContext;
      })();
      mmbizwxadevremote.WARemoteDebug_ConnectJsContext = (function() {
        function WARemoteDebug_ConnectJsContext(properties) {
          if (properties) {
            for (var keys = Object.keys(properties), i = 0; i < keys.length; ++i)
              if (properties[keys[i]] != null)
                this[keys[i]] = properties[keys[i]];
          }
        }
        WARemoteDebug_ConnectJsContext.prototype.jscontextId = "";
        WARemoteDebug_ConnectJsContext.create = function create(properties) {
          return new WARemoteDebug_ConnectJsContext(properties);
        };
        WARemoteDebug_ConnectJsContext.encode = function encode(message, writer) {
          if (!writer)
            writer = $Writer.create();
          if (message.jscontextId != null && message.hasOwnProperty("jscontextId"))
            writer.uint32(
              /* id 1, wireType 2 =*/
              10
            ).string(message.jscontextId);
          return writer;
        };
        WARemoteDebug_ConnectJsContext.encodeDelimited = function encodeDelimited(message, writer) {
          return this.encode(message, writer).ldelim();
        };
        WARemoteDebug_ConnectJsContext.decode = function decode(reader, length) {
          if (!(reader instanceof $Reader))
            reader = $Reader.create(reader);
          var end = length === void 0 ? reader.len : reader.pos + length, message = new $root.mmbizwxadevremote.WARemoteDebug_ConnectJsContext();
          while (reader.pos < end) {
            var tag = reader.uint32();
            switch (tag >>> 3) {
              case 1:
                message.jscontextId = reader.string();
                break;
              default:
                reader.skipType(tag & 7);
                break;
            }
          }
          return message;
        };
        WARemoteDebug_ConnectJsContext.decodeDelimited = function decodeDelimited(reader) {
          if (!(reader instanceof $Reader))
            reader = new $Reader(reader);
          return this.decode(reader, reader.uint32());
        };
        WARemoteDebug_ConnectJsContext.verify = function verify(message) {
          if (typeof message !== "object" || message === null)
            return "object expected";
          if (message.jscontextId != null && message.hasOwnProperty("jscontextId")) {
            if (!$util.isString(message.jscontextId))
              return "jscontextId: string expected";
          }
          return null;
        };
        WARemoteDebug_ConnectJsContext.fromObject = function fromObject(object) {
          if (object instanceof $root.mmbizwxadevremote.WARemoteDebug_ConnectJsContext)
            return object;
          var message = new $root.mmbizwxadevremote.WARemoteDebug_ConnectJsContext();
          if (object.jscontextId != null)
            message.jscontextId = String(object.jscontextId);
          return message;
        };
        WARemoteDebug_ConnectJsContext.toObject = function toObject(message, options) {
          if (!options)
            options = {};
          var object = {};
          if (options.defaults)
            object.jscontextId = "";
          if (message.jscontextId != null && message.hasOwnProperty("jscontextId"))
            object.jscontextId = message.jscontextId;
          return object;
        };
        WARemoteDebug_ConnectJsContext.prototype.toJSON = function toJSON() {
          return this.constructor.toObject(this, $protobuf.util.toJSONOptions);
        };
        return WARemoteDebug_ConnectJsContext;
      })();
      mmbizwxadevremote.WARemoteDebug_CustomMessage = (function() {
        function WARemoteDebug_CustomMessage(properties) {
          if (properties) {
            for (var keys = Object.keys(properties), i = 0; i < keys.length; ++i)
              if (properties[keys[i]] != null)
                this[keys[i]] = properties[keys[i]];
          }
        }
        WARemoteDebug_CustomMessage.prototype.method = "";
        WARemoteDebug_CustomMessage.prototype.payload = "";
        WARemoteDebug_CustomMessage.prototype.raw = $util.newBuffer([]);
        WARemoteDebug_CustomMessage.create = function create(properties) {
          return new WARemoteDebug_CustomMessage(properties);
        };
        WARemoteDebug_CustomMessage.encode = function encode(message, writer) {
          if (!writer)
            writer = $Writer.create();
          if (message.method != null && message.hasOwnProperty("method"))
            writer.uint32(
              /* id 1, wireType 2 =*/
              10
            ).string(message.method);
          if (message.payload != null && message.hasOwnProperty("payload"))
            writer.uint32(
              /* id 2, wireType 2 =*/
              18
            ).string(message.payload);
          if (message.raw != null && message.hasOwnProperty("raw"))
            writer.uint32(
              /* id 3, wireType 2 =*/
              26
            ).bytes(message.raw);
          return writer;
        };
        WARemoteDebug_CustomMessage.encodeDelimited = function encodeDelimited(message, writer) {
          return this.encode(message, writer).ldelim();
        };
        WARemoteDebug_CustomMessage.decode = function decode(reader, length) {
          if (!(reader instanceof $Reader))
            reader = $Reader.create(reader);
          var end = length === void 0 ? reader.len : reader.pos + length, message = new $root.mmbizwxadevremote.WARemoteDebug_CustomMessage();
          while (reader.pos < end) {
            var tag = reader.uint32();
            switch (tag >>> 3) {
              case 1:
                message.method = reader.string();
                break;
              case 2:
                message.payload = reader.string();
                break;
              case 3:
                message.raw = reader.bytes();
                break;
              default:
                reader.skipType(tag & 7);
                break;
            }
          }
          return message;
        };
        WARemoteDebug_CustomMessage.decodeDelimited = function decodeDelimited(reader) {
          if (!(reader instanceof $Reader))
            reader = new $Reader(reader);
          return this.decode(reader, reader.uint32());
        };
        WARemoteDebug_CustomMessage.verify = function verify(message) {
          if (typeof message !== "object" || message === null)
            return "object expected";
          if (message.method != null && message.hasOwnProperty("method")) {
            if (!$util.isString(message.method))
              return "method: string expected";
          }
          if (message.payload != null && message.hasOwnProperty("payload")) {
            if (!$util.isString(message.payload))
              return "payload: string expected";
          }
          if (message.raw != null && message.hasOwnProperty("raw")) {
            if (!(message.raw && typeof message.raw.length === "number" || $util.isString(message.raw)))
              return "raw: buffer expected";
          }
          return null;
        };
        WARemoteDebug_CustomMessage.fromObject = function fromObject(object) {
          if (object instanceof $root.mmbizwxadevremote.WARemoteDebug_CustomMessage)
            return object;
          var message = new $root.mmbizwxadevremote.WARemoteDebug_CustomMessage();
          if (object.method != null)
            message.method = String(object.method);
          if (object.payload != null)
            message.payload = String(object.payload);
          if (object.raw != null) {
            if (typeof object.raw === "string")
              $util.base64.decode(object.raw, message.raw = $util.newBuffer($util.base64.length(object.raw)), 0);
            else if (object.raw.length)
              message.raw = object.raw;
          }
          return message;
        };
        WARemoteDebug_CustomMessage.toObject = function toObject(message, options) {
          if (!options)
            options = {};
          var object = {};
          if (options.defaults) {
            object.method = "";
            object.payload = "";
            object.raw = options.bytes === String ? "" : [];
          }
          if (message.method != null && message.hasOwnProperty("method"))
            object.method = message.method;
          if (message.payload != null && message.hasOwnProperty("payload"))
            object.payload = message.payload;
          if (message.raw != null && message.hasOwnProperty("raw"))
            object.raw = options.bytes === String ? $util.base64.encode(message.raw, 0, message.raw.length) : options.bytes === Array ? Array.prototype.slice.call(message.raw) : message.raw;
          return object;
        };
        WARemoteDebug_CustomMessage.prototype.toJSON = function toJSON() {
          return this.constructor.toObject(this, $protobuf.util.toJSONOptions);
        };
        return WARemoteDebug_CustomMessage;
      })();
      return mmbizwxadevremote;
    })();
    module2.exports = $root;
  }
});

// src/index.ts
var import_node_fs2 = require("node:fs");
var import_node_events = require("node:events");
var import_node_path = __toESM(require("node:path"));
var frida4 = __toESM(require("frida"));

// node_modules/ws/wrapper.mjs
var import_stream = __toESM(require_stream(), 1);
var import_receiver = __toESM(require_receiver(), 1);
var import_sender = __toESM(require_sender(), 1);
var import_websocket = __toESM(require_websocket(), 1);
var import_websocket_server = __toESM(require_websocket_server(), 1);
var wrapper_default = import_websocket.default;

// src/platform/win32.ts
var frida = __toESM(require("frida"));
var WindowsPlatform = class {
  async findWmpfProcess() {
    const localDevice = await frida.getLocalDevice();
    const processes = await localDevice.enumerateProcesses({
      scope: frida.Scope.Metadata
    });
    const wmpfProcesses = processes.filter(
      (process2) => process2.name === "WeChatAppEx.exe"
    );
    const wmpfPids = wmpfProcesses.map(
      (p) => p.parameters.ppid !== void 0 ? Number(p.parameters.ppid) : 0
    );
    const wmpfPid = wmpfPids.sort(
      (a, b) => wmpfPids.filter((v) => v === a).length - wmpfPids.filter((v) => v === b).length
    ).pop();
    if (wmpfPid === void 0) {
      throw new Error("[frida] WeChatAppEx.exe process not found");
    }
    const wmpfProcess = processes.find(
      (process2) => process2.pid === wmpfPid
    );
    if (wmpfProcess === void 0) {
      throw new Error("[frida] wmpf browser process not found");
    }
    const wmpfProcessArgv = wmpfProcess.parameters.argv;
    const flueRuntimeDir = wmpfProcessArgv.find((e) => e.startsWith("--flue-runtime-dir"));
    const matchPath = flueRuntimeDir ? flueRuntimeDir : wmpfProcess.parameters.path;
    const wmpfVersionMatch = matchPath ? matchPath.match(/\d+/g) : "";
    const wmpfVersion = wmpfVersionMatch ? Number(wmpfVersionMatch.pop()) : 0;
    if (wmpfVersion === 0) {
      throw new Error("[frida] error in find wmpf version");
    }
    return { pid: Number(wmpfPid), version: wmpfVersion };
  }
};

// src/platform/linux.ts
var frida2 = __toESM(require("frida"));
var fs = __toESM(require("fs"));
function searchWmpfVersionInFile(filePath) {
  const buffer = fs.readFileSync(filePath);
  const binstr = buffer.toString("latin1");
  const regex = /wmpf_release\/([^\0]+)\0/;
  const match = regex.exec(binstr);
  if (match && match[1]) {
    const mainVersion = match[1].split("_").pop();
    const subRegex = new RegExp(`${mainVersion.replaceAll(".", "\\.")}\\.([^\0]+)\0`);
    const subMatch = subRegex.exec(binstr);
    if (subMatch && subMatch[1]) {
      return Number(subMatch[1]);
    }
  }
  return 0;
}
function findReadableProcessPath(pid, processPath) {
  if (fs.existsSync(processPath)) return processPath;
  const sandboxPath = `/proc/${pid}/root${processPath}`;
  return fs.existsSync(sandboxPath) ? sandboxPath : void 0;
}
var LinuxPlatform = class {
  async findWmpfProcess() {
    const localDevice = await frida2.getLocalDevice();
    const processes = await localDevice.enumerateProcesses({
      scope: frida2.Scope.Metadata
    });
    const pidMap = new Map(processes.map((p) => [p.pid, p]));
    const rootWmpf = processes.find((p) => {
      if (p.name !== "WeChatAppEx") return false;
      const ppid = Number(p.parameters.ppid);
      if (!ppid) return false;
      return pidMap.get(ppid)?.name !== "WeChatAppEx";
    });
    if (!rootWmpf) {
      throw new Error("[frida] WeChatAppEx root process not found");
    }
    const wmpfProcessPath = rootWmpf.parameters.path;
    const readableProcessPath = wmpfProcessPath ? findReadableProcessPath(rootWmpf.pid, wmpfProcessPath) : void 0;
    const wmpfVersion = readableProcessPath ? searchWmpfVersionInFile(readableProcessPath) : 0;
    if (wmpfVersion === 0) {
      throw new Error("[frida] error in find wmpf version");
    }
    return { pid: rootWmpf.pid, version: wmpfVersion };
  }
};

// src/platform/darwin.ts
var frida3 = __toESM(require("frida"));
var import_node_fs = require("node:fs");
var getWmpfVersion = async () => {
  const infoPlist = (await import_node_fs.promises.readFile("/Applications/WeChat.app/Contents/MacOS/WeChatAppEx.app/Contents/Info.plist")).toString();
  const wmpfVersion = infoPlist.match(
    /<key>\s*CFBundleVersion\s*<\/key>\s*<string>([^<]*)<\/string>/
  )?.[1];
  return Number(wmpfVersion);
};
var DarwinPlatform = class {
  async findWmpfProcess() {
    const localDevice = await frida3.getLocalDevice();
    const processes = await localDevice.enumerateProcesses({
      scope: frida3.Scope.Metadata
    });
    const helperProcess = processes.find(
      (p) => p.name === "WeChatAppEx Helper" && p.parameters.ppid
    );
    if (!helperProcess) {
      throw new Error("[frida] WeChatAppEx Helper process not found");
    }
    const wmpfPid = Number(helperProcess.parameters.ppid);
    const wmpfVersion = await getWmpfVersion();
    return { pid: wmpfPid, version: wmpfVersion };
  }
};

// src/platform/index.ts
function createPlatform() {
  const osPlatform = process.platform;
  switch (osPlatform) {
    case "win32":
      return new WindowsPlatform();
    case "linux":
      return new LinuxPlatform();
    case "darwin":
      return new DarwinPlatform();
    default:
      throw new Error(`Unsupported operating system: ${osPlatform}`);
  }
}
var platform = createPlatform();

// src/cli.ts
var import_node_util = require("node:util");
var DEBUG_PORT = 9421;
var CDP_PORT = 62e3;
var print_help = () => {
  console.log(`Usage: npx tsx src/index.ts [options]

Options:
  --debug-port <port>  Remote debug server port (default: ${DEBUG_PORT})
  --cdp-port <port>    CDP proxy server port (default: ${CDP_PORT})
  --debug-main         Output main process debug messages
  --debug-frida        Output Frida client messages
  --auto-detect        Automatically detect hook offsets (Windows x64)
  -h, --help           Show this help message`);
};
var parse_port = (name, value, defaultValue) => {
  if (value === void 0) {
    return defaultValue;
  }
  const port = Number(value);
  if (!Number.isInteger(port) || port < 1 || port > 65535) {
    throw new Error(`[main] invalid ${name}: ${value}`);
  }
  return port;
};
var parse_cli_options = () => {
  const { values } = (0, import_node_util.parseArgs)({
    options: {
      "debug-port": { type: "string" },
      "cdp-port": { type: "string" },
      "debug-main": { type: "boolean" },
      "debug-frida": { type: "boolean" },
      "auto-detect": { type: "boolean" },
      help: { type: "boolean", short: "h" }
    },
    allowPositionals: false
  });
  if (values.help) {
    print_help();
    process.exit(0);
  }
  return {
    debugPort: parse_port("--debug-port", values["debug-port"], DEBUG_PORT),
    cdpPort: parse_port("--cdp-port", values["cdp-port"], CDP_PORT),
    debugMain: values["debug-main"] ?? false,
    debugFrida: values["debug-frida"] ?? false,
    autoDetect: values["auto-detect"] ?? false
  };
};

// src/logger.ts
var create_logger = (options) => ({
  info: (...messages) => {
    console.log(...messages);
  },
  error: (...messages) => {
    console.error(...messages);
  },
  main_debug: (...messages) => {
    if (options.debugMain) {
      console.log(...messages);
    }
  },
  frida_debug: (...messages) => {
    if (options.debugFrida) {
      console.log(...messages);
    }
  }
});

// src/index.ts
var codex = require_RemoteDebugCodex();
var messageProto = require_WARemoteDebugProtobuf();
var DebugMessageEmitter = class extends import_node_events.EventEmitter {
};
var debugMessageEmitter = new DebugMessageEmitter();
var bufferToHexString = (buffer) => {
  return Array.from(new Uint8Array(buffer)).map((byte) => byte.toString(16).padStart(2, "0")).join("");
};
var debugServer = (options, logger) => {
  const wss = new import_websocket_server.default({ port: options.debugPort });
  logger.info(
    `[server] debug server running on ws://localhost:${options.debugPort}`
  );
  logger.info(`[server] debug server waiting for miniapp to connect...`);
  let messageCounter = 0;
  const onMessage = (message) => {
    logger.main_debug(
      `[miniapp] client received raw message (hex): ${bufferToHexString(message)}`
    );
    let unwrappedData = null;
    try {
      const decodedData = messageProto.mmbizwxadevremote.WARemoteDebug_DebugMessage.decode(
        message
      );
      unwrappedData = codex.unwrapDebugMessageData(decodedData);
      logger.main_debug(`[miniapp] [DEBUG] decoded data:`);
      logger.main_debug(unwrappedData);
    } catch (e) {
      logger.error(`[miniapp] miniapp client err: ${e}`);
    }
    if (unwrappedData === null) {
      return;
    }
    if (unwrappedData.category === "chromeDevtoolsResult") {
      debugMessageEmitter.emit("cdpmessage", unwrappedData.data.payload);
    }
  };
  wss.on("connection", (ws) => {
    logger.info("[miniapp] miniapp client connected");
    ws.on("message", onMessage);
    ws.on("error", (err) => {
      logger.error("[miniapp] miniapp client err:", err);
    });
    ws.on("close", () => {
      logger.info("[miniapp] miniapp client disconnected");
    });
  });
  debugMessageEmitter.on("proxymessage", (message) => {
    wss && wss.clients.forEach((client) => {
      if (client.readyState === wrapper_default.OPEN) {
        const rawPayload = {
          jscontext_id: "",
          op_id: Math.round(100 * Math.random()),
          payload: message.toString()
        };
        logger.main_debug(rawPayload);
        const wrappedData = codex.wrapDebugMessageData(
          rawPayload,
          "chromeDevtools",
          0
        );
        const outData = {
          seq: ++messageCounter,
          category: "chromeDevtools",
          data: wrappedData.buffer,
          compressAlgo: 0,
          originalSize: wrappedData.originalSize
        };
        const encodedData = messageProto.mmbizwxadevremote.WARemoteDebug_DebugMessage.encode(
          outData
        ).finish();
        client.send(encodedData, { binary: true });
      }
    });
  });
  return wss;
};
var proxyServer = (options, logger) => {
  const wss = new import_websocket_server.default({ port: options.cdpPort });
  logger.info(
    `[server] proxy server running on ws://localhost:${options.cdpPort}`
  );
  logger.info(
    `[server] link: devtools://devtools/bundled/inspector.html?ws=127.0.0.1:${options.cdpPort}`
  );
  const onMessage = (message) => {
    debugMessageEmitter.emit("proxymessage", message);
  };
  wss.on("connection", (ws) => {
    logger.info("[cdp] CDP client connected");
    ws.on("message", onMessage);
    ws.on("error", (err) => {
      logger.error("[cdp] CDP client err:", err);
    });
    ws.on("close", () => {
      logger.info("[cdp] CDP client disconnected");
    });
  });
  debugMessageEmitter.on("cdpmessage", (message) => {
    wss && wss.clients.forEach((client) => {
      if (client.readyState === wrapper_default.OPEN) {
        client.send(message);
      }
    });
  });
  return wss;
};
var autoDetectConfig = async (session, projectRoot, wmpfVersion) => {
  let detectorContent;
  try {
    detectorContent = (await import_node_fs2.promises.readFile(
      import_node_path.default.join(
        projectRoot,
        "frida/autodetect",
        `${process.platform}.js`
      )
    )).toString();
  } catch (e) {
    throw new Error("[frida] auto-detect script not found");
  }
  const detector = await session.createScript(detectorContent);
  const detectedConfig = new Promise(
    (resolve, reject) => {
      detector.message.connect((message) => {
        if (message.type === "error") {
          reject(
            new Error(
              `[frida] auto-detect failed: ${message.description}`
            )
          );
          return;
        }
        const payload = message.payload;
        if (payload.type === "wmpf-offsets" && payload.config) {
          resolve(payload.config);
        } else if (payload.type === "wmpf-offsets-error") {
          reject(
            new Error(
              `[frida] auto-detect failed: ${payload.error ?? "unknown error"}`
            )
          );
        }
      });
    }
  );
  try {
    await detector.load();
    return { Version: wmpfVersion, ...await detectedConfig };
  } finally {
    await detector.unload();
  }
};
var fridaServer = async (options, logger) => {
  const localDevice = await frida4.getLocalDevice();
  const { pid: wmpfPid, version: wmpfVersion } = await platform.findWmpfProcess();
  const session = await localDevice.attach(wmpfPid);
  const projectRoot = import_node_path.default.join(
    import_node_path.default.dirname(
      require.main && require.main.filename || process.mainModule && process.mainModule.filename || process.cwd()
    ),
    ".."
  );
  let scriptContent = null;
  try {
    scriptContent = (await import_node_fs2.promises.readFile(import_node_path.default.join(projectRoot, "frida/hook.js"))).toString();
  } catch (e) {
    throw new Error("[frida] hook script not found");
  }
  let configContent = null;
  if (options.autoDetect) {
    logger.info(`[frida] auto-detecting hook offsets...`);
    const config = await autoDetectConfig(session, projectRoot, wmpfVersion);
    configContent = JSON.stringify(config);
    logger.info(`[frida] detected hook offsets: ${configContent}`);
  } else {
    try {
      configContent = (await import_node_fs2.promises.readFile(
        import_node_path.default.join(
          projectRoot,
          `frida/config/${process.platform}`,
          `addresses.${wmpfVersion}.json`
        )
      )).toString();
      configContent = JSON.stringify(JSON.parse(configContent));
    } catch (e) {
      throw new Error(`[frida] version config not found: ${wmpfVersion}`);
    }
  }
  if (scriptContent === null || configContent === null) {
    throw new Error("[frida] unable to find hook script");
  }
  const script = await session.createScript(
    scriptContent.replace("@@CONFIG@@", configContent)
  );
  script.message.connect((message) => {
    if (message.type === "error") {
      logger.error("[frida client]", message);
      return;
    }
    logger.frida_debug("[frida client]", message.payload);
  });
  await script.load();
  logger.info(
    `[frida] script loaded, WMPF version: ${wmpfVersion}, pid: ${wmpfPid}`
  );
  logger.info(`[frida] you can now open any miniapps`);
  return session;
};
var main = async () => {
  const options = parse_cli_options();
  const logger = create_logger(options);
  const debugWss = debugServer(options, logger);
  const proxyWss = proxyServer(options, logger);
  const fridaSession = await fridaServer(options, logger);
  process.on("SIGINT", async () => {
    logger.info("[server] shutting down...");
    debugWss.close();
    proxyWss.close();
    await fridaSession.detach();
    process.exit(0);
  });
};
(async () => {
  await main();
})();
