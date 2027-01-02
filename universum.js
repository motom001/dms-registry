/*! Enthält @basis-app/ui 0.11.0 (Apache-2.0, https://github.com/motom001/basis-app) und preact 11.3.0:
The MIT License (MIT)

Copyright (c) 2015-present Jason Miller

Permission is hereby granted, free of charge, to any person obtaining a copy
of this software and associated documentation files (the "Software"), to deal
in the Software without restriction, including without limitation the rights
to use, copy, modify, merge, publish, distribute, sublicense, and/or sell
copies of the Software, and to permit persons to whom the Software is
furnished to do so, subject to the following conditions:

The above copyright notice and this permission notice shall be included in all
copies or substantial portions of the Software.

THE SOFTWARE IS PROVIDED "AS IS", WITHOUT WARRANTY OF ANY KIND, EXPRESS OR
IMPLIED, INCLUDING BUT NOT LIMITED TO THE WARRANTIES OF MERCHANTABILITY,
FITNESS FOR A PARTICULAR PURPOSE AND NONINFRINGEMENT. IN NO EVENT SHALL THE
AUTHORS OR COPYRIGHT HOLDERS BE LIABLE FOR ANY CLAIM, DAMAGES OR OTHER
LIABILITY, WHETHER IN AN ACTION OF CONTRACT, TORT OR OTHERWISE, ARISING FROM,
OUT OF OR IN CONNECTION WITH THE SOFTWARE OR THE USE OR OTHER DEALINGS IN THE
SOFTWARE.
*/
(()=>{var g,De,gt,I,ce,re,Ie,ee,Oe,de,fe,bt,K=Symbol.for("pv"),oe={},ae=[],yt=/^m(i|n|o|s|text|space)$/,pe=Array.isArray,He=ae.slice,j=Object.assign;function $(e){e&&e.parentNode&&e.remove()}function te(e,t,n,r,o){var a={type:e,props:t,key:n,ref:r,__k:null,__:null,__b:0,__e:null,__c:null,constructor:K,__v:o||++De,__i:-1,__u:0};return!o&&g.vnode&&g.vnode(a),a}function T(e){return e.children}function O(e,t){this.props=e,this.context=t,this.__g=0}function W(e,t){if(t!=null){for(var n;t<e.__k.length;t++)if((n=e.__k[t])&&n.__e)return n.__e;if(typeof e.type!="function"||e.props.__P)return null}return e.__&&W(e.__,e.__i+1)}function Re(e){(8&e.__g||(e.__g|=8,I.push(e),re++))&&ce==g.debounceRendering||((ce=g.debounceRendering)||queueMicrotask)(Be)}function Be(){try{for(var e,t,n,r,o,a,u,i=1;I.length;)if(g.__k&&g.__k(),I.length>i&&I.sort(Ie),e=I.shift(),i=I.length,e&&8&e.__g&&(o=e.__P)&&(r=(t=e.__v).__e,a=[],u=[],(n=j({constructor:K},t)).__v=t.__v+1,g.vnode&&g.vnode(n),he(o,n,t,e.__n,o.namespaceURI,32&t.__u?[r]:null,a,r||W(t),32&t.__u,u),n.__v=t.__v,n.__.__k[n.__i]=n,We(a,n,u),t.__=t.__e=null,n.__e!=r))for(;(n=n.__)&&n.__c&&!n.props.__P;)n.__e=null,n.__k.some(function(s){return s&&(n.__e=s.__e)})}finally{(re=I.length)&&(ce||queueMicrotask)(Be)}}function Ue(e,t,n,r,o,a,u,i,s,p,l){var m,d,_,f,S,v,b,h=r.__k||ae;for(pe(t)||(t=[t]),s=St(n,t,h,s,v=t.length),m=0;m<v;m++)(_=n.__k[m])!=null&&(d=~_.__i&&h[_.__i]||oe,_.__i=m,b=he(e,_,d,o,a,u,i,s,p,l),f=_.__e,(d.ref!=_.ref||8&d.__u)&&(d.ref&&ve(d.ref,null,_,d),_.ref&&l.push(_.ref,_.__c||f,_)),S=S||f,!(4&_.__u)||_.__v&&s&&s==d.__e&&typeof _.type=="function"?typeof _.type=="function"&&b!==void 0?s=b:f&&(s=f.nextSibling):s=$e(_,s,e,!d.__v),d.__&&(d.__=d.__e=null),_.__u&=-21);return n.__e=S,s}function St(e,t,n,r,o){var a,u,i,s,p,l,m,d,_,f=n.length,S=f,v=0,b=0,h=e.__k=Array(o);for(a=0;a<o;a++)(u=t[a])!=null&&typeof u!="boolean"&&typeof u!="function"?(typeof u!="object"||u.constructor===String?u=h[a]=te(null,u):pe(u)?u=h[a]=te(T,{children:u}):u.constructor===K&&u.__b?u=h[a]=te(u.type,u.props,u.key,u.ref,u.__v):h[a]=u,s=a+v,u.__=e,u.__b=e.__b+1,i=null,~(p=u.__i=Et(u,n,s,S))&&(S--,(i=n[p])&&(i.__u|=2)),i&&i.__v?(u.__u|=16,p==s-1?v--:p==s+1?v++:p!=s&&(p>s?v--:v++,b=1)):(~p||(o>f?v--:o<f&&v++),typeof u.type!="function"&&(u.__u|=4))):h[a]=null;if(b){for(l=[],m=[],a=0;a<o;a++)if((u=h[a])&&16&u.__u){for(v=0,d=l.length;v<d;)l[_=v+d>>1]<u.__i?v=_+1:d=_;l[v]=u.__i,m[a]=v+1}for(v=l.length;a--;)m[a]&&(m[a]==v?v--:h[a].__u|=4)}if(S)for(a=0;a<f;a++)!(i=n[a])||2&i.__u||(i.__e==r&&(r=W(i)),ge(i,i));return r}function $e(e,t,n,r){var o,a,u,i,s;if(typeof e.type=="function"){if(e.props.__P)return t;if(o=e.__k)for(a=0;a<o.length;a++)(u=o[a])&&(u.__=e,t=$e(u,t,n,!1));return t}for(t&&!t.parentNode&&(t=W(e))&&!t.parentNode&&(t=null),i=e.__e,s=t;s&&s.nodeType==8;)s=s.nextSibling;for(i!=s&&(!r&&n.moveBefore&&i.parentNode?n.moveBefore(i,t):n.insertBefore(i,t||null)),t=i;(t=t&&t.nextSibling)&&t.nodeType==8&&!t.data.startsWith("$s"););return t}function me(e,t){return t=t||[],e!=null&&typeof e!="boolean"&&(pe(e)?e.some(function(n){me(n,t)}):t.push(e)),t}function Et(e,t,n,r){var o,a=e.key,u=e.type,i=t[n],s=i&&!(2&i.__u);if(i===null&&a==null||s&&a==i.key&&u==i.type)return n;if(r>(s?1:0)){for(o=n-1;o>=0;o--)if((i=t[o])&&!(2&i.__u)&&a==i.key&&u==i.type)return o;for(o=n+1;o<t.length;o++)if((i=t[o])&&!(2&i.__u)&&a==i.key&&u==i.type)return o}return-1}function Fe(e,t,n){n==null&&(n=""),t[0]=="-"?e.setProperty(t,n):e[t]=n}function Q(e,t,n,r,o){var a,u;if(t=="style")if(typeof n=="string")e.style.cssText=n;else{if(typeof r=="string"&&(e.style.cssText=r=""),r)for(t in r)n&&t in n||Fe(e.style,t);if(n)for(t in n)r&&n[t]===r[t]||Fe(e.style,t,n[t])}else if(t[0]=="o"&&t[1]=="n")typeof n!="function"&&(n=null),(e.__e||(e.__e={}))[t]=n,n&&typeof r=="function"||(u=fe[t]||(fe[t]=xt(t)),(e.__a||(e.__a={}))[t]=de,a=t!=(t=t.replace(Oe,"$1")),(t=t.slice(2))[0]<"a"&&(t=t.toLowerCase()),n?e.addEventListener(t,u,a):e.removeEventListener(t,u,a));else{if(o=="http://www.w3.org/2000/svg")t=t.replace(/xlink(H|:h)/,"h").replace(/sName$/,"s");else if(t!="width"&&t!="height"&&t!="href"&&t!="list"&&t!="form"&&t!="tabIndex"&&t!="download"&&t!="rowSpan"&&t!="colSpan"&&t!="role"&&t!="popover"&&t in e)try{return void(e[t]=n??"")}catch{}if(typeof n=="function")return;n==null||n===!1&&t[4]!="-"?e.removeAttribute(t):e.setAttribute(t,t=="popover"&&n==1?"":n)}}function xt(e){return function(t){var n=this.__e;if(n){if(n=n[e],t[ee]==null)t[ee]=de++;else if(t[ee]<this.__a[e])return;return n(g.event?g.event(t):t)}}}function he(e,t,n,r,o,a,u,i,s,p){var l,m,d,_,f,S,v,b,h,E,y,X,Y,B,M,V,P,k,R=t.type;if(t.constructor!==K)return null;128&n.__u&&(s=32&n.__u,l=n.__c.__z)&&(t.__u|=s,m=a=[],l.nodeType==8?i=ne(l,a):a.push(l),i=a[0]||i),(l=g.__b)&&l(t);e:if(typeof R=="function"){d=u.length;try{if(b=t.props,h=(l=R.prototype)&&l.render,E=(l=R.contextType)&&r[l.__c],y=l?E?E.props.value:l.__:r,(_=n.__c)?(t.__c=_,2&_.__g&&(_.__g|=1)):(h?t.__c=_=new R(b,y):(t.__c=_=new O(b,y),_.constructor=R,_.render=Ct),E&&E.sub(_),_.state||(_.state={}),_.__n=r,_.__g|=8,_.__h=[],_.__k=[]),h&&(_.__s||(_.__s=_.state),R.getDerivedStateFromProps&&(_.__s==_.state&&(_.__s=j({},_.__s)),j(_.__s,R.getDerivedStateFromProps(b,_.__s)))),f=_.props,S=_.state,_.__v=t,n.__c){if(b!==f&&h&&!R.getDerivedStateFromProps&&_.componentWillReceiveProps&&_.componentWillReceiveProps(b,y),t.__v==n.__v&&!(8&_.__g)||!(4&_.__g)&&_.shouldComponentUpdate&&_.shouldComponentUpdate(b,_.__s,y)===!1){t.__v!=n.__v&&(_.props=b,_.state=_.__s,_.__g&=-9),t.__e=n.__e,t.__k=n.__k,t.__k.some(function(N){N&&(N.__=t)}),ae.push.apply(_.__h,_.__k),_.__k=[],_.__h.length&&u.push(_),i=W(n);break e}_.componentWillUpdate&&_.componentWillUpdate(b,_.__s,y),h&&_.componentDidUpdate&&_.__h.push(function(){_.componentDidUpdate(f,S,v)})}else h&&!R.getDerivedStateFromProps&&_.componentWillMount&&_.componentWillMount(),h&&_.componentDidMount&&_.__h.push(_.componentDidMount);_.context=y,_.props=b,_.__P=e,_.__g&=-5,X=g.__r,Y=h?1:25;do _.__g&=-9,X&&X(t),l=_.render(_.props,_.state=_.__s,_.context);while(8&_.__g&&--Y);h&&(ae.push.apply(_.__h,_.__k),_.__k=[]),_.state=_.__s,_.getChildContext&&(r=j({},r,_.getChildContext())),h&&n.__c&&_.getSnapshotBeforeUpdate&&(v=_.getSnapshotBeforeUpdate(f,S)),B=l&&l.type===T&&l.key==null?l.props.children:l,b.__P&&(l=i,o=(e=b.__P).namespaceURI,s=a=null,n.props&&n.props.__P!=e&&(n.__k.some(function(N){N&&ge(N,N)}),n.__k=null),i=n.__k&&W(n,0)),i=Ue(e,B,t,n,r,o,a,u,i,s,p),b.__P&&(t.__e=null,i=l),t.__u&=-161,m&&m.some($),_.__h.length&&u.push(_),1&_.__g&&(_.__g&=-4)}catch(N){if(u.length=d,t.__v=null,s||a)if(N&&N.then){if(t.__u|=128|s,a){for(~(P=a.indexOf(i||void 0))||(P=a.length);(k=a[P-1])&&k.nodeType==8;)P--;for(;P<a.length;P++)if(k=a[P])if(a[P]=null,M){if(k==V)break}else{if(k.nodeType!=8)break;k.data.startsWith("$s")&&(V=ne(M=k))}}if(!M){for(;i&&i.nodeType==8&&i.nextSibling;)i=i.nextSibling;M=i}(l=ne(M=t.__c.__z||(t.__c.__z=M)))?(t.__e=M,i=l):t.__e=i,i=i&&i.nextSibling}else a&&a.some($);else t.__e=n.__e;t.__k||(t.__k=n.__k||[]),t.__k.some(function(J){J&&(J.__=t)}),N&&N.then||je(t),(l=n.__c)&&l.__v!=t&&((t.__c=l).__v=t),g.__e(N,t,n)}}else i=t.__e=kt(n.__e,t,n,r,o,a,u,s,p,e);return(l=g.diffed)&&l(t),i}function ne(e,t){if(e&&e.nodeType==8&&e.data.startsWith("$s"))for(var n=1;e=e.nextSibling;){if(e.nodeType==8){if(e.data.startsWith("$s"))n++;else if(e.data.startsWith("/$s")&&!--n)return e}t&&t.push(e)}}function je(e){e&&(e.__c&&(e.__c.__g|=4),e.__k&&e.__k.some(je))}function We(e,t,n){for(var r=0;r<n.length;)ve(n[r++],n[r++],n[r++]);g.__c&&g.__c(t,e),e.some(function(o){try{e=o.__h,o.__h=[],e.some(function(a){a.call(o)})}catch(a){g.__e(a,o.__v)}})}function kt(e,t,n,r,o,a,u,i,s,p){var l,m,d,_,f,S,v,b,h=n.props||oe,E=t.props,y=t.type;if(y=="svg"?o="http://www.w3.org/2000/svg":y=="math"?o="http://www.w3.org/1998/Math/MathML":o||(o="http://www.w3.org/1999/xhtml"),a){for(l=0;l<a.length;l++)if((f=a[l])&&(y?f.localName==y:f.nodeType==3)){e=f,a[l]=null;break}}if(!e){if(b=p.ownerDocument||document,!y)return b.createTextNode(E);e=b.createElementNS(o,y,E.is?E:p),i&&(g.__m&&g.__m(t,a),i=!1),a=null}if(y){if(p=y=="template"&&e.content||e,a=y=="textarea"&&E.defaultValue!=null?null:a&&He.call(p.childNodes),!i&&a)for(h={},l=0;l<e.attributes.length;l++)h[(f=e.attributes[l]).name]=f.value;for(l in h)f=h[l],l=="dangerouslySetInnerHTML"?d=f:l=="children"||l in E||l=="value"&&"defaultValue"in E||l=="checked"&&"defaultChecked"in E||Q(e,l,null,f,o);for(l in E)f=E[l],l=="children"?_=f:l=="dangerouslySetInnerHTML"?m=f:l=="value"?S=f:l=="checked"?v=f:i&&typeof f!="function"||h[l]===f||Q(e,l,f,h[l],o);m?(i||d&&(m.__html==d.__html||m.__html==e.innerHTML)||(e.innerHTML=m.__html),t.__k=[]):(d&&(e.textContent=""),(y=="foreignObject"||o=="http://www.w3.org/1998/Math/MathML"&&yt.test(y))&&(o="http://www.w3.org/1999/xhtml"),Ue(p,_,t,n,r,o,a,u,a?a[0]:n.__k&&W(n,0),i,s),a&&a.some($)),i&&y!="textarea"||(l="value",y=="progress"&&S==null?e.removeAttribute(l):S==null||S===e[l]&&(y!="progress"||S)||Q(e,l,S,h[l],o),l="checked",v!=null&&v!=e[l]&&Q(e,l,v,h[l],o))}else h===E||i&&e.data==E||(e.data=E);return e}function ve(e,t,n,r){try{typeof e=="function"?t?t.__x=e(t)||1:r&&(r=r.__c||r.__e)&&(t=r.__x)&&(r.__x=null,typeof t=="function"?t():e(null)):e.current=t}catch(o){g.__e(o,n)}}function ge(e,t,n){var r,o,a,u;if(g.unmount&&g.unmount(e),!(r=e.ref)||r.current&&r.current!=e.__e||ve(r,null,t,e),r=e.__c){if(r.componentWillUnmount)try{r.componentWillUnmount()}catch(i){g.__e(i,t)}r.__P=r.__n=null}if(r=e.__k)for(u=0;u<r.length;u++)r[u]&&ge(r[u],t,typeof e.type!="function"||n&&!e.props.__P);n||((r=e.__c)&&(r=r.__z)&&(o=ne(r,a=[]))&&(r==e.__e&&a.some($),$(o),$(r)),$(e.__e)),e.__e=e.__c=e.__=null}function Ct(e,t,n){return this.constructor(e,n)}function be(e,t){var n,r,o,a;g.__&&g.__(e,t),t.nodeType==9&&(t=t.documentElement),r=(n=e&&32&e.__u)?null:t.__k,t.__k=te(T,{children:[e]}),o=[],a=[],he(t,t.__k,r||oe,oe,t.namespaceURI,r?null:t.firstChild?He.call(t.childNodes):null,o,r?r.__e:t.firstChild,n,a),We(o,t.__k,a),t.__k.props.children=null}g={__e:function(e,t,n,r){for(var o,a,u;t=t.__;)if((o=t.__c)&&(t=o.__v)&&!(1&o.__g)){o.__g|=4;try{if((u=(a=o.constructor)&&a.getDerivedStateFromError)&&o.setState(a.getDerivedStateFromError(e)),o.componentDidCatch&&(o.componentDidCatch(e,r||{}),u=1),u&&8&o.__g)return void(o.__g|=2)}catch(i){e=i}}throw re=0,e}},De=0,gt=function(e){return e!=null&&e.constructor===K},O.prototype.setState=function(e,t){var n=this.__s;n&&n!=this.state||(n=this.__s=j({},this.state)),typeof e=="function"&&(e=e(j({},n),this.props)),e&&(j(n,e),this.__v&&(t&&this.__k.push(t),Re(this)))},O.prototype.forceUpdate=function(e){this.__v&&(this.__g|=4,e&&this.__h.push(e),Re(this))},O.prototype.render=T,I=[],re=0,Ie=function(e,t){return e.__v.__b-t.__v.__b},ee=Symbol(),Oe=/(PointerCapture)$|Capture$/i,de=0,fe={},bt=0;var Tt=Symbol.for("pv"),wt=0;function c(e,t,n,r,o,a){t||(t={});var u,i,s=t;if("ref"in s&&typeof e!="function")for(i in s={},t)i=="ref"?u=t[i]:s[i]=t[i];var p={type:e,props:s,key:n,ref:u,__k:null,__:null,__b:0,__e:null,__c:null,constructor:Tt,__v:--wt,__i:-1,__u:0};return(o||a)&&(p.__source=o,p.__self=a),g.vnode&&g.vnode(p),p}var Ye,A,Xe,ye=Object.is,q=0,Je=[],ie=[],C=g,Ve=C.__r,Ke=C.diffed,ze=C.__c,qe=C.unmount;function _e(e){var t=Ye++;C.__h&&C.__h(A,t,q||e),q=0;var n=A.__H||(A.__H={__:[],__h:[]});return n.__[t]||(n.__[t]={})}function D(e){return q=1,Qe(nt,e)}function Qe(e,t,n){var r,o=_e(2);return o.t=e,o.__c||(o.__=[n?n(t):nt(void 0,t),function(a){var u=(o.__N||o.__)[0],i=o.t(u,a);ye(u,i)||(o.__N=[i,o.__[1]],o.__c.setState({}))}],o.__c=A,A.__f||(A.__f=!0,A.shouldComponentUpdate=(r=A.shouldComponentUpdate,function(a,u,i){var s=this.__H;if(!s)return!0;var p=!1,l=this.props!=a;if(s.__.some(function(d){d.__N&&(p=!0,ye(d.__[0],d.__N[0])||(l=!0))}),r){var m=r.call(this,a,u,i);return p?m||l:m}return!p||l}))),o.__}function F(e,t){var n=_e(3);!C.__s&&tt(n.__H,t)&&(n.__P=!0,n.__=e,n.u=t,A.__H.__h.push(n))}function L(e){return q=5,Ee(function(){return{current:e}},[])}function Ee(e,t){var n=_e(7);return tt(n.__H,t)&&(n.__=e(),n.__H=t),n.__}function G(e,t){return q=8,Ee(function(){return e},t)}function se(){for(var e=_e(11),t=A.__v;!e.__;){var n=t.__c||t,r=n.__m||!t.__&&(n.__m=["P0",0]);r&&(e.__=r[0]+"-"+r[1]++),t=t.__}return e.__}function et(e){for(var t,n=[],r=function(){try{z(t)}catch(o){e?C.__e(o,{__:(t=t.__P)&&t.__v}):(t.__c=function(){throw o},n.push(t))}};t=ie.shift();)r();ie=n}function Nt(){var e;do for(et(1);e=Je.shift();){var t=e.__H;if(e.__P&&t)try{t.__h.some(z),t.__h.some(Se),t.__h=[]}catch(n){t.__h=[],C.__e(n,e.__v)}}while(ie.length)}C.__k=et,C.__r=function(e){Ve&&Ve(e);var t=e.__c,n=t.__H;n&&(A==t?t.__h=[]:(n.__h.some(z),n.__h.some(Se)),n.__h=[],n.__.some(function(r){r.__N&&(r.__=r.__N),r.u=r.__N=void 0})),A=t,Ye=0},C.diffed=function(e){Ke&&Ke(e);var t=e.__c;t&&t.__H&&(t.__H.__h.length&&Ze(Je.push(t)),t.__H.__.some(function(n){n.u&&(n.__H=n.u)})),A=null},C.__c=function(e,t){t.some(function(n){try{n.__h.some(z),n.__h=n.__h.filter(function(r){return!r.__||Se(r)})}catch(r){n.__h=[function(){throw r}]}}),ze&&ze(e,t)},C.unmount=function(e){qe&&qe(e);var t,n,r=e.__c;r&&r.__H&&(r.__H.__.some(function(o){try{if(o.__P&&o.__c){if(n===void 0){for(n=e.__;n&&(!n.__c||!n.__c.__P);)n=n.__;n=n&&n.__c}o.__P=n,Ze(ie.push(o))}else z(o)}catch(a){t=a}}),r.__H=void 0,t&&C.__e(t,r.__v))};var Ge=typeof requestAnimationFrame=="function";function At(e){var t=function(){clearTimeout(n),Ge&&cancelAnimationFrame(r),setTimeout(e)},n=setTimeout(t,35),r=Ge&&requestAnimationFrame(t)}function Ze(e){e!=1&&Xe==C.requestAnimationFrame||((Xe=C.requestAnimationFrame)||At)(Nt)}function z(e){var t=e.__c;typeof t=="function"&&(e.__c=void 0,t())}function Se(e){e.__c=e.__()}function tt(e,t){return!e||e.length!=t.length||t.some(function(n,r){return!ye(n,e[r])})}function nt(e,t){return typeof t=="function"?t(e):t}var rt=Object.assign;var Rt=/^(-|f[lo].*[^se]$|g.{5,}[^ps]$|z|o[pr]|(W.{5})?[lL]i.*(t|mp)$|an|(bo|s).{4}Im|sca|m.{6}[ds]|ta|c.*[st]$|wido|ini|asp|fill|st)/;var Ft=Symbol.for("react.element"),Dt=/^(?:accent|alignment|arabic|baseline|cap|clip(?!PathU)|color|dominant|fill|flood|font|glyph(?!R)|horiz|image(?!S)|letter|lighting|marker(?!H|W|U)|overline|paint|pointer|shape|stop|strikethrough|stroke|text(?!L)|transform|underline|unicode|units|v|vector|vert|word|writing|x(?!C))[A-Z]/,It=/[A-Z0-9]/g,Ot=typeof document<"u";var Ht=function(e){return/fil|che|rad/.test(e)};O.prototype.isReactComponent=!0,["componentWillMount","componentWillReceiveProps","componentWillUpdate"].forEach(function(e){Object.defineProperty(O.prototype,e,{configurable:!0,get:function(){return this["UNSAFE_"+e]},set:function(t){Object.defineProperty(this,e,{configurable:!0,writable:!0,value:t})}})});var ot=g.event;g.event=function(e){return ot&&(e=ot(e)),e.persist=function(){},e.isPropagationStopped=function(){return this.cancelBubble},e.isDefaultPrevented=function(){return this.defaultPrevented},e.nativeEvent=e};var Bt={configurable:!0,get:function(){return this.class}},at=g.vnode;g.vnode=function(e){if(typeof e.type=="string")(function(r){var o=r.props,a=r.type,u={},i=a.indexOf("-")==-1;for(var s in o){var p=o[s];if(!(s=="value"&&"defaultValue"in o&&p==null||Ot&&s=="children"&&a=="noscript"||s=="class"||s=="className")){if(s=="style"&&p&&p.constructor==Object){var l=void 0;for(var m in p)typeof p[m]!="number"||Rt.test(m)||(l||(l=p=rt({},p)),p[m]+="px")}else if(s=="defaultValue"&&"value"in o&&o.value==null)s="value";else if(s=="download"&&p===!0)p="";else if(s=="translate"&&p==="no")p=!1;else if(s[0]=="o"&&s[1]=="n"){var d=s.toLowerCase();d=="ondoubleclick"?s="ondblclick":d!="onchange"||a!="input"&&a!="textarea"||Ht(o.type)?d=="onfocus"?s="onfocusin":d=="onblur"&&(s="onfocusout"):d=s="oninput",d=="oninput"&&u[s=d]&&(s="oninputCapture")}else i&&s!="children"&&Dt.test(s)?s=s.replace(It,"-$&").toLowerCase():p===null&&(p=void 0);u[s]=p}}a=="select"&&(function(_,f){var S=f.defaultValue!=null?f.defaultValue:f.multiple&&Array.isArray(f.value)?f.value:null;S!=null&&(f.value=me(_.children).forEach(function(v){v.props.selected=f.multiple?S.indexOf(v.props.value)!=-1:S==v.props.value}))})(o,u),o.class&&!o.className?(u.class=o.class,Object.defineProperty(u,"className",Bt)):o.className&&(u.class=u.className=o.className),r.props=u})(e);else if(typeof e.type=="function"&&("ref"in e.props&&"prototype"in e.type&&e.type.prototype.render&&(e.ref=e.props.ref,delete e.props.ref),e.type.defaultProps)){var t=rt({},e.props);for(var n in e.type.defaultProps)t[n]===void 0&&(t[n]=e.type.defaultProps[n]);e.props=t}e.ref&&!("ref"in e.props)&&Object.defineProperty(e.props,"ref",{value:e.ref,configurable:!0,writable:!0}),e.$$typeof=Ft,at&&at(e)};var w={narrowUpTo:820,minLeft:140,maxLeft:420,minMiddle:240,minRight:320,tab:32,step:20,bigStep:80};function it(e){let t=e<=1100;return{left:t?180:220,middle:t?280:340,leftFolded:!1,rightFolded:!1}}function _t(e,t,n){let r=e.leftFolded?w.tab:Math.min(w.maxLeft,Math.max(w.minLeft,e.left));if(!n.middle||!n.right)return{left:r,middle:0,rightFolded:!1,columns:`${String(r)}px minmax(0px, 1fr)`};let o=ke(e.middle,r,t);return e.rightFolded?{left:r,middle:o,rightFolded:!0,columns:`${String(r)}px minmax(0px, 1fr) ${String(w.tab)}px`}:{left:r,middle:o,rightFolded:!1,columns:`${String(r)}px ${String(o)}px minmax(0px, 1fr)`}}function xe(e,t){return Math.max(w.minMiddle,t-e-w.minRight)}function st(e){return Math.min(w.maxLeft,Math.max(w.minLeft,Math.round(e)))}function ke(e,t,n){return Math.max(w.minMiddle,Math.min(Math.round(e),xe(t,n)))}function ut(e,t){if(!e)return t;try{let n=JSON.parse(e);return!n||typeof n!="object"?t:{left:typeof n.left=="number"?n.left:t.left,middle:typeof n.middle=="number"?n.middle:t.middle,leftFolded:typeof n.leftFolded=="boolean"?n.leftFolded:t.leftFolded,rightFolded:typeof n.rightFolded=="boolean"?n.rightFolded:t.rightFolded}}catch{return t}}var le={left:"Views",right:"Details",fold:"Fold {name} away",drag:"Drag to change the width of {name}; tap to fold it away; Home returns to the usual width",line:"Drag to change the width; double-click returns to the usual width",width:"{px} pixels",open:"Open {name}",openTitled:"Open {name}: {title}"},Te={left:"Ansichten",right:"Details",fold:"{name} einklappen",drag:"Ziehen \xE4ndert die Breite von {name}, Tippen klappt ein, Pos1 stellt die \xFCbliche Breite wieder her",line:"Ziehen \xE4ndert die Breite, ein Doppelklick stellt die \xFCbliche wieder her",width:"{px} Pixel",open:"{name} aufklappen",openTitled:"{name} aufklappen: {title}"};function H(e,t){return e.replace(/\{(\w+)\}/gu,(n,r)=>t[r]??n)}var lt="basis-app:three-columns-reset",ct=40;function Ut(e,t,n){return`${e}:columns:${t}:${n}`}function ue(){return typeof innerWidth=="number"?innerWidth:1600}function pt(e){let t=ue();return{...it(t),...e?.(t)}}function Ce(e,t){let n=pt(t);try{return ut(localStorage.getItem(e),n)}catch{return n}}function we({place:e,person:t="",storagePrefix:n="basis-app",open:r,middle:o=!0,right:a=!0,narrowUpTo:u=w.narrowUpTo,usual:i,texts:s,className:p,data:l,children:m}){let d={...le,...s},_=Ut(n,e,t),[f,S]=D(()=>Ce(_,i)),v=L(i);v.current=i;let[b,h]=D(()=>ue()>u),E=L(null);F(()=>{S(Ce(_,v.current));let x=()=>{S(Ce(_,v.current))};return addEventListener(lt,x),()=>{removeEventListener(lt,x)}},[_]),F(()=>{let x=()=>{h(ue()>u)};return x(),addEventListener("resize",x),()=>{removeEventListener("resize",x)}},[u]);let y=G(x=>{S(x);try{localStorage.setItem(_,JSON.stringify(x))}catch{}},[_]),X=L(r);F(()=>{r&&r!==X.current&&f.rightFolded&&y({...f,rightFolded:!1}),X.current=r},[r]);let Y=x=>{if(!f.rightFolded||!(x.target instanceof Element))return;x.target.closest("a[href]")?.closest(".ba-col--middle")&&y({...f,rightFolded:!1})},B=f.rightFolded&&o&&a,[M,V]=D("");F(()=>{let x=E.current?.querySelector(".ba-col--right");if(!B||!r||!x){V("");return}let U=()=>{V((x.querySelector("h1, h2")?.textContent??"").trim())};U();let Le=new MutationObserver(U);return Le.observe(x,{childList:!0,subtree:!0,characterData:!0}),()=>{Le.disconnect()}},[B,r]);let P=E.current?.clientWidth||ue(),k=_t(f,P,{middle:o,right:a}),R=b?{gridTemplateColumns:k.columns}:void 0,N=pt(i),J=["ba-three",b?"ba-three--wide":"",b&&f.leftFolded?"ba-three--left-folded":"",b&&B?"ba-three--right-folded":"",o?"":"ba-three--no-middle",a?"":"ba-three--no-right",p??""].filter(Boolean);return c("div",{...l,ref:E,className:J.join(" "),"data-place":e,style:R,onClickCapture:Y,children:[c("div",{className:"ba-col ba-col--left",children:m[0]}),o&&c("div",{className:"ba-col ba-col--middle",children:m[1]}),(a||!o)&&c("div",{className:"ba-col ba-col--right",children:m[2]}),b&&(f.leftFolded?c(ft,{side:"left",label:H(d.open,{name:d.left}),text:d.left,onOpen:()=>{y({...f,leftFolded:!1})}}):c(dt,{side:"left",x:k.left,value:k.left,min:w.minLeft,max:w.maxLeft,label:H(d.fold,{name:d.left}),hint:H(d.drag,{name:d.left}),lineHint:d.line,width:d.width,start:()=>k.left,onMove:(x,U)=>{y({...f,left:st(U+x)})},onFold:()=>{y({...f,leftFolded:!0})},onReset:()=>{y({...f,leftFolded:!1,left:N.left})}})),b&&o&&a&&(B?c(ft,{side:"right",label:M?H(d.openTitled,{name:d.right,title:M}):H(d.open,{name:d.right}),text:M?$t(M):d.right,onOpen:()=>{y({...f,rightFolded:!1})}}):c(dt,{side:"right",x:k.left+k.middle,value:k.middle,min:w.minMiddle,max:xe(k.left,P),label:H(d.fold,{name:d.right}),hint:H(d.drag,{name:d.right}),lineHint:d.line,width:d.width,start:()=>k.middle,onMove:(x,U)=>{y({...f,middle:ke(U+x,k.left,P)})},onFold:()=>{y({...f,rightFolded:!0})},onReset:()=>{y({...f,rightFolded:!1,middle:N.middle})}}))]})}function $t(e){return e.length>ct?`${e.slice(0,ct-1).trimEnd()} \u2026`:e}function mt({to:e}){return c("svg",{viewBox:"0 0 16 16",width:"16",height:"16","aria-hidden":"true",focusable:"false",children:c("path",{d:e==="left"?"M10 3.5 5.5 8 10 12.5":"M6 3.5 10.5 8 6 12.5",fill:"none",stroke:"currentColor",strokeWidth:"1.75",strokeLinecap:"round",strokeLinejoin:"round"})})}function ft(e){return c("button",{type:"button",className:`ba-tab ba-tab--${e.side}`,"aria-label":e.label,title:e.label,onClick:e.onOpen,children:[c(mt,{to:e.side==="left"?"right":"left"}),c("span",{className:"ba-tab__text",children:e.text})]})}function dt(e){return c(T,{children:[c(jt,{...e}),c(Wt,{...e})]})}function ht({start:e,onMove:t},n){let r=L(null),[o,a]=D(!1),u=()=>{let i=r.current;return r.current=null,a(!1),document.body.classList.remove("ba-dragging"),i};return{dragging:o,handlers:{onPointerDown:i=>{i.button===0&&(i.currentTarget.setPointerCapture(i.pointerId),r.current={x:i.clientX,from:e(),moved:!1})},onPointerMove:i=>{let s=r.current;if(!s)return;let p=i.clientX-s.x;!s.moved&&Math.abs(p)<4||(s.moved||(s.moved=!0,a(!0),document.body.classList.add("ba-dragging")),t(p,s.from))},onPointerUp:()=>{let i=u();i&&!i.moved&&n?.()},onPointerCancel:()=>{u()}}}}function jt(e){let{dragging:t,handlers:n}=ht(e);return c("div",{className:`ba-divider${t?" ba-divider--dragging":""}`,style:{left:e.x},"aria-hidden":"true",title:e.lineHint,onDoubleClick:e.onReset,...n})}function Wt(e){let{dragging:t,handlers:n}=ht(e,e.onFold),r=o=>{if(o.key==="ArrowLeft"||o.key==="ArrowRight"){o.preventDefault();let a=o.shiftKey?w.bigStep:w.step;e.onMove(o.key==="ArrowLeft"?-a:a,e.start())}else o.key==="Home"?(o.preventDefault(),e.onReset()):o.key==="End"&&(o.preventDefault(),e.onMove(e.max-e.value,e.start()))};return c("button",{type:"button",className:`ba-grip ba-grip--${e.side}${t?" ba-grip--dragging":""}`,style:{left:e.x},role:"separator","aria-orientation":"vertical","aria-valuenow":Math.round(e.value),"aria-valuemin":Math.round(e.min),"aria-valuemax":Math.round(e.max),"aria-valuetext":H(e.width,{px:String(Math.round(e.value))}),"aria-label":e.label,title:e.hint,onDoubleClick:e.onReset,onKeyDown:r,onClick:o=>{o.detail===0&&e.onFold()},...n,children:c(mt,{to:e.side})})}var Ae={areas:"Areas",workbench:"Workbench",home:"Go to the start page",searchOpen:"Search",searchClear:"Clear search",searchClose:"Close search",myAccount:"My account",administer:"Administer {app}",endAdmin:"End administration",inAdminMode:"in administration mode",signOut:"Sign out",adminTitle:"You are administering {app}.",adminLine:"Administration",adminMinutesLeft:"{minutes} min left",signedInAs:"Signed in as {name}",backToOwn:"Back to my own account"},Me={areas:"Bereiche",workbench:"Werkbank",home:"Zur Startseite",searchOpen:"Suchen",searchClear:"Suche leeren",searchClose:"Suche schlie\xDFen",myAccount:"Mein Konto",administer:"{app} verwalten",endAdmin:"Verwaltung beenden",inAdminMode:"im Verwaltungsmodus",signOut:"Abmelden",adminTitle:"Du verwaltest gerade {app}.",adminLine:"Verwaltung",adminMinutesLeft:"noch {minutes} Min.",signedInAs:"Angemeldet als {name}",backToOwn:"Zur\xFCck zum eigenen Konto"},Ne=(e,t)=>e.replace(/\{(\w+)\}/g,(n,r)=>r in t?String(t[r]):n);function Pe({brand:e,home:t,appName:n,areas:r,current:o,search:a,action:u,account:i,texts:s}){let p=c("header",{className:"ba-appbar","data-anchor":"appbar",children:[c("a",{className:"ba-appbar__brand",href:t,title:s.home,"data-anchor":"appbar.home",children:e}),r.length>0&&c("nav",{className:"ba-appbar__areas","aria-label":s.areas,"data-anchor":"appbar.areas",children:r.map(l=>c("a",{href:l.href,className:"ba-appbar__area","aria-current":l.id===o?"page":void 0,...l.anchor?{"data-anchor":l.anchor}:{},children:l.label},l.id))}),a?c(Vt,{search:a,texts:s}):c("span",{className:"ba-appbar__gap"}),(u||i)&&c("div",{className:"ba-appbar__end",children:[u,i&&c(Kt,{account:i,appName:n,texts:s})]})]});return i?.signedInAs?c(T,{children:[c(vt,{name:i.signedInAs.name,back:i.signedInAs.back,texts:s}),p]}):p}function vt({name:e,back:t,texts:n}){return c("section",{className:"ba-asbar","aria-label":Ne(n.signedInAs,{name:e}),"data-anchor":"asbar",children:[c("p",{role:"status",children:c("strong",{children:Ne(n.signedInAs,{name:e})})}),c("form",{method:"post",action:t,children:c("button",{type:"submit",className:"ba-button ba-button--small",children:n.backToOwn})})]})}function Xt(e){return e instanceof HTMLElement?e.isContentEditable||!!e.closest('input, textarea, select, [contenteditable="true"], [role="textbox"], [role="combobox"]'):!1}function Vt({search:e,texts:t}){let{value:n,onChange:r,onEnter:o,label:a,placeholder:u,shortcut:i=!0}=e,s=L(null),p=L(null),l=se(),[m,d]=D(!1),_=m||n!=="",f=L(!1),S=G(()=>{f.current=!0,d(!0),s.current?.focus()},[]);F(()=>{f.current&&(f.current=!1,s.current?.focus())}),F(()=>{if(!i)return;let h=E=>{E.key!=="/"||E.ctrlKey||E.metaKey||E.altKey||E.defaultPrevented||Xt(E.target)||document.querySelector("dialog[open]")||(E.preventDefault(),S())};return addEventListener("keydown",h),()=>removeEventListener("keydown",h)},[i,S]);let v=()=>{r(""),d(!1),requestAnimationFrame(()=>p.current?.focus())},b=h=>{h.key==="Escape"?n?(h.preventDefault(),h.stopPropagation(),r("")):m&&p.current?.getClientRects().length&&(h.preventDefault(),v()):h.key==="Enter"&&!h.nativeEvent.isComposing&&o?.(n)};return c("div",{className:`ba-appbar__search${_?" ba-appbar__search--open":""}`,role:"search","aria-label":a,"data-anchor":"appbar.search",children:[c("button",{ref:p,type:"button",className:"ba-appbar__magnifier","aria-label":t.searchOpen,"aria-expanded":_,"aria-controls":l,onClick:S,children:c(Z,{name:"search"})}),c("div",{className:"ba-appbar__field",children:[c(Z,{name:"search"}),c("label",{htmlFor:l,className:"ba-sr",children:a}),c("input",{ref:s,id:l,type:"search",enterKeyHint:"search",autoComplete:"off",spellCheck:!1,value:n,placeholder:u,"aria-keyshortcuts":i?"/":void 0,onChange:h=>r(h.target.value),onKeyDown:b}),i&&!n&&c("kbd",{className:"ba-appbar__key","aria-hidden":"true",children:"/"}),n&&c("button",{type:"button",className:"ba-appbar__clear","aria-label":t.searchClear,onClick:()=>{r(""),s.current?.focus()},children:c(Z,{name:"close"})}),c("button",{type:"button",className:"ba-appbar__close","aria-label":t.searchClose,onClick:v,children:c(Z,{name:"close"})})]})]})}function Kt({account:e,appName:t,texts:n}){let[r,o]=D(!1),a=L(null),u=L(null),i=se();F(()=>{if(!r)return;let m=f=>{a.current?.contains(f.target)||o(!1)},d=f=>{f.key==="Escape"&&(o(!1),u.current?.focus())},_=()=>o(!1);return addEventListener("pointerdown",m),addEventListener("keydown",d),addEventListener("popstate",_),()=>{removeEventListener("pointerdown",m),removeEventListener("keydown",d),removeEventListener("popstate",_)}},[r]);let s=e.adminMode,p=m=>()=>{o(!1),m?.()},l=m=>m.href?c("a",{className:"ba-appbar__entry",href:m.href,onClick:p(m.onSelect),children:m.label},m.id):c("button",{type:"button",className:"ba-appbar__entry",onClick:p(m.onSelect),children:m.label},m.id);return c("div",{className:"ba-appbar__account",ref:a,children:[c("button",{ref:u,type:"button",className:"ba-appbar__who","aria-expanded":r,"aria-controls":r?i:void 0,"data-anchor":"appbar.account",onClick:()=>o(!r),children:[c("span",{className:"ba-appbar__name",children:e.name}),c(Z,{name:"down"})]}),r&&c("div",{className:"ba-appbar__menu",id:i,children:[c("div",{className:"ba-appbar__menuhead",children:[c("strong",{children:e.name}),(e.detail||s?.on)&&c("span",{children:[e.detail,s?.on?n.inAdminMode:void 0].filter(Boolean).join(" \xB7 ")})]}),e.accountHref!==void 0&&l({id:"account",label:n.myAccount,href:e.accountHref}),s?.allowed&&(s.on?l({id:"admin-end",label:n.endAdmin,onSelect:s.end}):l({id:"admin-start",label:Ne(n.administer,{app:t}),onSelect:s.start})),e.items?.map(l),e.signOut&&l({id:"sign-out",label:n.signOut,onSelect:e.signOut})]})]})}function Z({name:e}){return c("svg",{className:"ba-appbar__glyph",viewBox:"0 0 24 24",width:"16",height:"16","aria-hidden":"true",children:c("path",{d:e==="search"?"M10.5 3a7.5 7.5 0 0 1 5.9 12.1l4.3 4.3-1.4 1.4-4.3-4.3A7.5 7.5 0 1 1 10.5 3Zm0 2a5.5 5.5 0 1 0 0 11 5.5 5.5 0 0 0 0-11Z":e==="close"?"m6.4 5 5.6 5.6L17.6 5 19 6.4 13.4 12l5.6 5.6-1.4 1.4-5.6-5.6L6.4 19 5 17.6 10.6 12 5 6.4Z":"m7 9.5 5 5 5-5 1.4 1.4-6.4 6.4-6.4-6.4Z",fill:"currentColor"})})}var zt=900,qt={verbindungen:e=>({left:e>1080?218:186,middle:e-(e>1080?218:186)-320}),beispiel:e=>({left:e>1080?218:186,middle:e>1080?310:250})};function Gt({en:e,ansicht:t,ansichten:n,name:r,zeichen:o,suche:a,offen:u,spalten:i,aktion:s}){return c(T,{children:[c(Pe,{brand:c(T,{children:[o&&c("span",{"aria-hidden":"true",dangerouslySetInnerHTML:{__html:o}}),r]}),home:"#verbindungen",appName:"Ablago",areas:n.map(p=>({id:p.id,label:p.name,href:`#${p.id}`})),current:t,search:a,action:s,texts:{...e?Ae:Me,areas:e?"Display":"Darstellung",home:r}}),c(we,{place:`universum-${t}`,person:String(Math.round(innerWidth/160)),storagePrefix:"ablago-katalog",narrowUpTo:zt,usual:qt[t],open:u,texts:{...e?le:Te,left:i[0],right:i[1]},className:t,children:[c("nav",{id:"pakete","aria-label":i[0]}),c("div",{id:"mitte"}),c("div",{id:"rechts"})]})]})}window.ABLAGO_OBERFLAECHE=(e,t)=>be(c(Gt,{...t,aktion:t.auswahl&&c("button",{type:"button",class:"knopf haupt",id:"auswahl",onClick:t.auswahl.zeige,children:t.auswahl.text})}),e);})();
(() => {
'use strict';
/* Deutsch und Englisch nebeneinander; Namen und Texte aus den Paketen bleiben deutsch und sind so ausgezeichnet */
const EN = document.documentElement.lang === 'en',
  tr = (de, en) => (EN ? en : de),
  DE = EN ? ' lang="de"' : '';
const { P, T, S, W, FORM } = window.ABLAGO_UNIVERSUM;
const platz = document.getElementById('universum'),
  HIN = platz.dataset.wurzel;
platz.dataset.sprache = EN ? 'en' : 'de';
const wurzel = platz.attachShadow({ mode: 'open' });
const sy = n => `<svg class="sy" viewBox="0 0 24 24" aria-hidden="true">${FORM[n] || FORM['file-signature']}</svg>`;
const paketChip = p => `<span class="chip"${DE}>${sy(P[p].s)}${P[p].n}</span>`;

/* Was die Person braucht: Haken an Mappentypen, daraus entsteht am Ende die Paketliste */
const WAHL = new Set();
let zaehlen = () => {};
/* Drei Stände: selbst gewählt (true), kommt mit einem gewählten Paket automatisch mit (mixed, grau), nichts (false) */
const kommtMit = p => [...WAHL].some(t => MIT[T[t].p].has(p));
const hakenStand = t => (WAHL.has(t) ? 'true' : kommtMit(T[t].p) ? 'mixed' : 'false');
const hakenHilfe = t =>
  ({ true: tr('ausgewählt', 'selected'), mixed: tr('kommt automatisch mit', 'comes along automatically'), false: tr('brauche ich', 'I need this') })[
    hakenStand(t)
  ];
const haken = (t, text = '') =>
  `<button class="hk${text && ' lang'}" role="checkbox" aria-checked="${hakenStand(t)}" data-w="${t}" title="${hakenHilfe(t)}"${text ? '' : ` aria-label="${T[t].n}: ${hakenHilfe(t)}"`}><i><svg viewBox="0 0 24 24" aria-hidden="true"><path d="M5 12.5l4.5 4.5L19 7.5"/></svg></i>${text}</button>`;
const hakenUm = t => {
  WAHL.has(t) ? WAHL.delete(t) : WAHL.add(t);
  for (const b of wurzel.querySelectorAll('[data-w]')) {
    const x = b.dataset.w;
    b.setAttribute('aria-checked', hakenStand(x));
    b.title = hakenHilfe(x);
    if (b.ariaLabel) b.ariaLabel = `${T[x].n}: ${hakenHilfe(x)}`;
  }
  zaehlen();
};

/* Links die Pakete (app.js), in der Mitte die Mappentypen eines Pakets, rechts eine Beispielmappe, wie Ablago sie zeigen würde */
function vorschauZeigen(mitte, rechts, st, { male }) {
  mitte.innerHTML = '<section class="liste"></section>';
  rechts.innerHTML = '<article class="mappe"></article>';
  const liste = mitte.querySelector('.liste'),
    mappe = rechts.querySelector('.mappe');
  function hin(typ, n = 0) {
    Object.assign(st, { paket: T[typ].p, typ, n, reg: 0 });
    neu();
    male();
  }
  function neu() {
    const ty = Object.keys(T).filter(t => T[t].p === st.paket),
      p = P[st.paket],
      S0 = S[st.paket];
    if (!st.typ) return hin(ty[0]);
    const kinder = e => S0.filter(s => (s.e || null) === e),
      ast = s => `<li>${s.n}${kinder(s.k).length ? `<ul>${kinder(s.k).map(ast).join('')}</ul>` : ''}</li>`,
      fristen = kinder('basis:fristen').flatMap(f => kinder(f.k));
    liste.innerHTML = `<h2${DE}>${p.n}</h2><p class="leise"${DE}>${p.b}</p><h3>${tr('Mappentypen', 'Folder types')}</h3><ul class="typen"${DE}>${ty.map(t => `<li><button data-t="${t}" aria-current="${t === st.typ}">${sy(T[t].s)}<span><b>${T[t].n}</b><small>${T[t].b}</small></span></button>${haken(t)}</li>`).join('')}</ul>
      <details class="ansichten"><summary>${tr('Ansichten', 'Views')} (${S0.filter(s => s.t.length).length})</summary><ul${DE}>${kinder(null)
        .filter(s => s.t.length || kinder(s.k).length)
        .map(ast)
        .join('')}${fristen.length ? `<li>${tr('Fristen', 'Deadlines')}<ul>${fristen.map(ast).join('')}</ul></li>` : ''}</ul></details>`;
    zeigMappe();
  }
  function zeigMappe() {
    const t = st.typ,
      M = T[t],
      n = st.n,
      r = M.r[st.reg] || M.r[0];
    const zahl = x => (x.a === 'dokumente' ? M.d.length : x.a === 'verknuepfungen' ? (x.q || []).filter(y => T[y.t]).length * 2 || '' : '');
    mappe.innerHTML = `<p class="hinweis">${tr('Beispiel mit erfundenen Werten, erzeugt aus den Angaben im Paket.', 'An example with made-up values, built from what the package says.')}<button class="schalter" role="switch" aria-checked="${st.werte}" id="werte"><i></i>${tr('Beispielwerte', 'Example values')}</button></p>
      <div class="titel"><p><span${DE}>${M.n}</span>${paketChip(M.p)}</p><h2${DE}>${st.werte ? titel(t, n) : M.n}</h2>${haken(t, tr('Brauche ich', 'I need this'))}</div>
      <div class="blatt"${DE}><div class="reiter" role="tablist">${M.r.map((x, i) => `<button role="tab" data-r="${i}" aria-selected="${x === r}">${x.n}${zahl(x) ? `<i>${zahl(x)}</i>` : ''}</button>`).join('')}</div><div class="inhalt">${{ felder, dokumente, verknuepfungen, protokoll }[r.a](t, r, n)}</div></div>`;
  }
  const zeitEn = z => {
    const [n, e] = z.split(' '),
      w = { tage: 'day', wochen: 'week', monate: 'month', jahre: 'year' }[e] || e;
    return +n === 1 ? `one ${w}` : `${n} ${w}s`;
  };
  const feldHtml = (t, f, n) => {
    if (f.t === 'tabelle') return tabelle(f, n);
    const w = wert(t, f, n),
      breit = /langtext|formatiert/.test(f.t);
    let innen;
    if (!st.werte) innen = `<span class="wert art">${feldart(f)}</span>`;
    else if (w.ziel) innen = `<button class="wert verweis" data-t="${w.ziel}" data-n="${w.zn}">${sy(T[w.ziel].s)}<span>${w.w}</span></button>`;
    else if (f.t === 'auswahl')
      innen = `<select class="wert" aria-label="${f.l}">${f.o.map(o => `<option ${w.w === o ? 'selected' : ''}>${o}</option>`).join('')}</select>`;
    else
      innen = `<span class="wert ${breit ? 'lang' : ''} ${f.be ? 'fest' : ''}">${w.w || '&nbsp;'}${f.t === 'datum' ? sy('calendar-clock') : ''}</span>`;
    return `<div class="feld ${breit ? 'breit' : ''}"><label>${f.l} ${f.p || f.be ? '' : '<small>(optional)</small>'}</label>${innen}${
      f.e
        ? `<p class="erinnert">${tr('Erinnert', 'Reminds you')} ${
            EN
              ? zeitEn(f.e)
              : f.e
                  .replace(/^1 monate/, 'einen Monat')
                  .replace(/^1 tage/, 'einen Tag')
                  .replace('tage', 'Tage')
                  .replace('monate', 'Monate')
                  .replace('wochen', 'Wochen')
          } ${tr('vorher', 'before')}</p>`
        : f.h && !breit
          ? `<p>${f.h}</p>`
          : ''
    }</div>`;
  };
  function felder(t, r, n) {
    let warum = '',
      html = '';
    const spaeter = [];
    for (const k of r.f || []) {
      const ab = (r.ab || []).find(a => a.v === k);
      if (ab) {
        warum = sichtbar(t, ab.a, n);
        if (!warum) html += `<h3>${ab.n}</h3>`;
      }
      const f = feldVon(t, k);
      if (!f) continue;
      const grund = warum || sichtbar(t, f.a, n);
      if (grund) spaeter.push([f, grund]);
      else html += feldHtml(t, f, n);
    }
    return `<div class="felder">${html}</div>${spaeter.length ? `<details><summary>${spaeter.length === 1 ? tr('Ein weiteres Feld erscheint', 'One more field appears') : spaeter.length + tr(' weitere Felder erscheinen', ' more fields appear')} ${tr('nur, wenn es passt', 'only when it applies')}</summary><ul>${spaeter.map(([f, g]) => `<li><b>${f.l}</b><span>${g}</span></li>`).join('')}</ul></details>` : ''}`;
  }
  const tabelle = (f, n) => {
    const s = T[f.q],
      k = s.tr
        .map(x => feldVon(f.q, x))
        .filter(Boolean)
        .slice(0, 5);
    return `<div class="feld breit"><label>${f.l} <small>(optional)</small></label><div class="roll"><table><tr>${k.map(x => `<th>${x.l}</th>`).join('')}</tr>${[0, 1].map(i => `<tr>${k.map(x => `<td>${st.werte ? wert(f.q, x, i).w : feldart(x).split(':')[0]}</td>`).join('')}</tr>`).join('')}</table></div></div>`;
  };
  const dokumente = t =>
    T[t].d.length
      ? `<ul class="doks">${T[t].d.map(d => `<li><span class="papier"><b>${d}</b><i></i><i></i><i></i><i></i></span>${d}</li>`).join('')}</ul><p class="leise">${tr('Solche Unterlagen erkennt Ablago für diese Mappe.', 'Ablago recognises documents like these for this folder.')}</p>`
      : `<p class="leise">${tr('Hier liegen die Dokumente der Mappe. Das Paket nennt dafür keine Beispiele.', 'The documents of the folder are kept here. The package gives no examples.')}</p>`;
  function verknuepfungen(t, r) {
    if (r.q)
      return r.q
        .filter(x => T[x.t])
        .map(
          x =>
            `<h3>${T[x.t].mz}</h3><ul class="verw">${[0, 1]
              .map(
                n =>
                  `<li><button data-t="${x.t}" data-n="${n}">${sy(T[x.t].s)}<span>${st.werte ? titel(x.t, n) : T[x.t].n}<small>${T[x.t].tr
                    .map(k => feldVon(x.t, k))
                    .filter(f => f && f.k !== x.f && !T[x.t].ti.includes('{' + f.k))
                    .slice(0, 2)
                    .map(f => (st.werte ? `${f.l}: ${wert(x.t, f, n).w}` : f.l))
                    .join(' · ')}</small></span></button></li>`,
              )
              .join('')}</ul>`,
        )
        .join('');
    const l = NACHBARN[t].filter(x => x.her.length);
    return l.length
      ? `<p class="leise">${tr('Diese Mappen können hierher verweisen:', 'These folders can point here:')}</p><ul class="verw">${l.map(x => `<li><button data-t="${x.t}" data-n="0">${sy(T[x.t].s)}<span>${T[x.t].n}<small>${tr('Feld', 'Field')} ${x.her.map(f => `„${f.l}“`).join(', ')}${T[x.t].p !== T[t].p ? `, ${tr('Paket', 'package')} ${P[T[x.t].p].n}` : ''}</small></span></button></li>`).join('')}</ul>`
      : `<p class="leise">${tr('Auf diesen Mappentyp verweist kein anderer.', 'No other folder type points to this one.')}</p>`;
  }
  const protokoll = () =>
    `<ul class="hist"><li><b>${tr('Mappe angelegt', 'Folder created')}</b><span>Lena Becker</span></li></ul><p class="leise">${tr('Ablago hält hier jede Änderung fest.', 'Ablago records every change here.')}</p>`;

  mitte.onclick = rechts.onclick = e => {
    const b = e.target.closest('button');
    if (!b) return;
    if (b.dataset.w) return hakenUm(b.dataset.w);
    if (b.id === 'werte') {
      st.werte = !st.werte;
      zeigMappe();
      wurzel.getElementById('werte').focus();
      return;
    }
    if (b.dataset.r) {
      st.reg = +b.dataset.r;
      zeigMappe();
      mappe.querySelector('[aria-selected=true]').focus();
      return;
    }
    if (b.dataset.t) {
      hin(b.dataset.t, +(b.dataset.n || 0));
      rechts.parentNode.scrollTop = 0;
      if (innerWidth <= 900) mappe.scrollIntoView();
    }
  };
  st.geh = x => {
    Object.assign(st, x);
    neu();
    male();
  };
  neu();
  return () => {
    mitte.onclick = rechts.onclick = null;
  };
}

/* Nachbarn je Mappentyp: hin = eigene Felder, die dorthin zeigen, her = Felder von dort */
const NACHBARN = {};
for (const t in T) NACHBARN[t] = [];
for (const t in T)
  for (const f of T[t].fe)
    if (f.t === 'referenz')
      for (const z of [...(f.z || []), ...(f.zo || [])]) {
        if (!T[z] || z === t) continue;
        const trag = (a, b, art) => {
          let x = NACHBARN[a].find(y => y.t === b);
          if (!x) NACHBARN[a].push((x = { t: b, hin: [], her: [] }));
          x[art].push(f);
        };
        trag(t, z, 'hin');
        trag(z, t, 'her');
      }

/* Macht aus der Beschreibung eines Mappentyps eine Beispielmappe.
   Reihenfolge je Feld: Beispiel im Hilfetext des Pakets, Vorgabe des Pakets, sonst der gemeinsame Beispielsatz hier. */
const HEUTE = new Date();
const SATZ = {
  /* einmal für alle Pakete, je Feldkennung drei Beispiele */
  vorname: ['Lena', 'Jonas', 'Tom'],
  nachname: ['Becker', 'Becker', 'Becker'],
  strasse: ['Lindenstraße', 'Ahornweg', 'Birkenallee'],
  hausnummer: ['23', '7', '31'],
  ort: ['Ahornfeld', 'Seefeld', 'Ahornfeld'],
  gegenstand: ['Waschmaschine', 'Kühlschrank', 'Laptop'],
  taetigkeit: ['Technikerin', 'Erzieher', 'Buchhalterin'],
  abteilung: ['Einkauf', 'Service', 'Buchhaltung'],
  fin: ['WMU5T000000012345', 'WMU5T000000067890', 'WMU5T000000024680'],
  hsn: ['0005', '0588', '0603'],
  tsn: ['AAB', 'BHF', 'ACD'],
  jahr: ['2026', '2024', '2023'],
  impfstoff: ['Musterimpfstoff', 'Beispielimpfstoff', 'Musterimpfstoff'],
  bezeichnung: ['Kundendienst', 'Umbau Bad', 'Neuer Zaun'],
  beschreibung: ['Dichtung ersetzt', 'Arbeitszeit', 'Anfahrt'],
  kuerzel: ['VW', 'EK', 'SV'],
  grund: ['Airbag prüfen', 'Software', 'Bremsleitung'],
  bereiche: ['Aufbewahrung, Zugriff', 'Scannen', 'Sicherung'],
  wohnflaeche: ['128', '74', '56'],
  grundstueck: ['412', '380', '0'],
  kilometerstand: ['48.200', '61.350', '12.900'],
  stand: ['4.812', '7.330', '215'],
  hubraum: ['1.498', '999', '1.968'],
  turnus: ['12', '24', '12'],
  zimmer: ['4', '3', '2'],
  satz: ['19 %', '7 %', '0 %'],
  menge: ['1', '3', '2'],
  nr: ['1', '2', '3'],
};
const EIGEN = {
  /* wo eine Feldkennung je Mappentyp etwas anderes meint; '' = das Beispiel des Pakets nehmen */
  'basis:person.titel': [' ', ' ', ' '],
  'basis:ablageort.name': ['', 'Aktenschrank', 'Bankschließfach'],
  'haus:immobilie.bezeichnung': ['', 'Mehrfamilienhaus Ulmenstraße 10', 'Wohnung Birkenallee 7a'],
  'fahrzeuge:fahrzeug.bezeichnung': ['', 'Motorrad', 'Wohnmobil'],
  'fahrzeuge:gutachten.gegenstand': ['', 'Anhängerkupplung', 'Fahrwerk'],
  'gesundheit:behandlungsfall.bezeichnung': ['', 'Kreuzbandriss', 'Zahnkorrektur'],
  'gesundheit:therapie.bezeichnung': ['Ibuprofen 400', 'Lymphdrainage', 'Sehtraining'],
  'vermietung:wohnung.bezeichnung': ['', 'EG rechts', '1. OG links'],
  'vertraege:vertrag.bezeichnung': ['', 'Hausrat', 'Garage Birkenallee'],
  'vertraege:vertragsart.name': ['Mobilfunk', 'Versicherung', 'Miete'],
  'kontierung:sachkonto.bezeichnung': ['', 'Telefon', 'Miete'],
  'kontierung:steuerschluessel.bezeichnung': ['', 'Umsatzsteuer 7 %', 'Steuerfrei'],
  'kontierung:kostenstelle.name': ['', 'Verwaltung', 'Vertrieb'],
  'kontierung:kostenstelle.nummer': ['', '4200', '4300'],
  'kontierung:sachkonto.nummer': ['', '4920', '4210'],
  'kontierung:kostentraeger.name': ['Werkstatt', 'Beratung', 'Montage'],
  'kontierung:organisationseinheit.name': ['', 'Verwaltung', 'Werkstatt'],
  'compliance:konfiguration.zeitraum': ['2026', '2025', '2024'],
  'compliance:konfiguration.ablago_version': ['0.355.1', '0.341.0', '0.320.0'],
  'compliance:nachweise.monat': ['12/2026', '11/2026', '10/2026'],
  'compliance:verfahren.kopie_wo': ['Im Bürosafe', 'Im Bürosafe', 'Im Bürosafe'],
  'fahrzeuge:fahrzeugpapiere.typgenehmigung': ['e1*2007/46*0123*05', 'e1*2007/46*0123*05', 'e1*2007/46*0123*05'],
  'fahrzeuge:fahrzeugpapiere.emissionsklasse': ['Euro 6d', 'Euro 5', 'Euro 6d'],
  'fahrzeuge:hauptuntersuchung.digitaler_bericht': [' ', ' ', ' '],
};
const ORGANISATIONEN = {
  haendler: ['Elektro Ahorn', 'Möbel Beispiel', 'Technik Muster'],
  bank: ['Ahornbank', 'Beispielbank', 'Ahornbank'],
  fachbetrieb: ['Heizung Beispiel', 'Schornsteinfeger Muster', 'Dach & Fach Muster'],
  pruefstelle: ['Prüfstelle Muster'],
  behoerde: ['Stadt Ahornfeld', 'Finanzamt Ahornfeld', 'Kreis Beispiel'],
  zulassungsstelle: ['Zulassungsstelle Ahornfeld'],
  arbeitgeber: ['Muster GmbH', 'Beispiel AG', 'Kita Sonnenweg'],
  praxis: ['Praxis Beispiel', 'Klinik Ahornfeld', 'Zahnarzt Muster'],
  arzt: ['Praxis Beispiel'],
  einrichtung: ['Grundschule Ahornfeld', 'Hochschule Beispiel', 'Kita Sonnenweg'],
  steuerberater: ['Kanzlei Beispiel'],
  verwalter: ['Hausverwaltung Muster'],
  stelle: ['Standesamt Ahornfeld'],
  anbieter: ['Muster Versicherung', 'Beispiel Vorsorge', 'Muster Versicherung'],
  nachlassgericht: ['Amtsgericht Ahornfeld'],
  werkstatt: ['Autohaus Muster'],
  name: ['Stadtwerke Ahornfeld', 'Elektro Ahorn', 'Muster Versicherung'],
  vertragspartner: ['Funkwelt', 'Muster Versicherung', 'Hausverwaltung Muster'],
  kaution_konto: ['Ahornbank'],
};
const VON = { 'aemter:bescheid': 'behoerde', 'vertraege:vertrag': 'vertragspartner', 'finanzen:steuernachweis': 'arbeitgeber' };
const FORMATE = {
  telefon: '0123 555 010',
  email: 'lena@example.org',
  plz: '12345',
  internetseite: 'www.example.org',
  iban: 'DE00 0000 0000 0000 0000 00',
  nummernbereich: '100–199',
};
const aus = (l, n) => l[n % l.length],
  streu = s => {
    let h = 7;
    for (const c of s) h = (h * 31 + c.charCodeAt(0)) % 9973;
    return h;
  };
const feldVon = (t, k) => T[t].fe.find(f => f.k === k);

function datum(f, tk, n) {
  const spaeter = f.max !== 'heute' && (f.e || /bis$|bis_|faellig|naechst|ende|ablauf|frist/.test(f.k)),
    h = streu(tk + f.k) % 60;
  const d = new Date(HEUTE.getFullYear(), HEUTE.getMonth(), HEUTE.getDate() + (spaeter ? 9 + (h % 40) + n * 23 : -(12 + h + n * 38)));
  const z = x => String(x).padStart(2, '0');
  return f.g === 'monat' ? `${z(d.getMonth() + 1)}.${d.getFullYear()}` : `${z(d.getDate())}.${z(d.getMonth() + 1)}.${d.getFullYear()}`;
}
/* „z. B. …“ aus dem Hilfetext */
function ausHilfe(h = '') {
  const a = h.match(/z\. ?B\. ([^]*)/);
  if (!a) return '';
  const zitat = a[1].match(/^„([^“]+)“/);
  return zitat ? zitat[1] : a[1].split(/ – |; |\. |, steht|\.$| für /)[0].trim();
}
/* Liefert { w: Text, ziel, zn: Mappentyp und Nummer des Verweises, frei: true, wenn das Paket selbst kein Beispiel nennt } */
function wert(tk, f, n = 0, tiefe = 0) {
  const h = streu(tk + f.k),
    hilfe = ausHilfe(f.h);
  switch (f.t) {
    case 'text': {
      if (f.k === 'name' && tk === 'basis:organisation') return { w: aus(ORGANISATIONEN.name, n), frei: true };
      const eigen = EIGEN[tk + '.' + f.k];
      if (eigen && eigen[n % 3]) return { w: eigen[n % 3].trim(), frei: !hilfe };
      if (f.fmt && FORMATE[f.fmt]) return { w: FORMATE[f.fmt] };
      if (hilfe && n === 0 && !(/nummer$/.test(f.k) && !/\d/.test(hilfe))) return { w: f.h.includes('„') ? hilfe : hilfe.split(/, | oder /)[0] };
      if (f.std !== undefined) return { w: String(f.std) };
      if (/kennzeichen$/.test(f.k) && tk.startsWith('fahrzeuge')) return { w: aus(['MU-ST 123', 'MU-ST 456', 'MU-ST 789'], n), frei: true };
      if (SATZ[f.k]) return { w: aus(SATZ[f.k], n), frei: true };
      if (/nummer|_nr|zeichen|referenz|code|pruefwert|_az|hash/.test(f.k))
        return { w: `${String.fromCharCode(65 + (h % 24))}-${10000 + ((h * 7 + n * 131) % 89999)}`, frei: true };
      return { w: hilfe.split(', ')[0] || 'Beispieltext', frei: !hilfe };
    }
    case 'langtext':
    case 'formatiert':
      return hilfe ? { w: hilfe } : { w: 'Eigener Text', frei: true };
    case 'zusammengesetzt':
      return { w: fuelle(tk, f.vl, n, tiefe) };
    case 'datum':
      return { w: datum(f, tk, n) };
    case 'zahl': {
      if (SATZ[f.k]) return { w: aus(SATZ[f.k], n), frei: true };
      const z = hilfe.match(/^[\d.,]+/);
      return z && !n ? { w: z[0] } : { w: String(Math.max(f.min || 0, Math.min(f.max || 1e9, 1 + ((h + n * 3) % 9)))), frei: true };
    }
    case 'betrag':
      return { w: ((h % 420) + 18 + n * 64 + 0.9).toLocaleString('de-DE', { minimumFractionDigits: 2 }) + ' €', frei: true };
    case 'prozent':
      return { w: aus(SATZ.satz, n), frei: true };
    case 'zeitraum':
      return { w: hilfe && /^\d/.test(hilfe) ? hilfe : aus(['12 Monate', '3 Monate', '1 Monat'], h % 3), frei: true };
    case 'janein':
      return { w: h % 2 ? 'Ja' : 'Nein' };
    case 'passwort':
      return { w: '••••••••' };
    case 'auswahl': {
      const o = f.o || [];
      if (f.std && !n) return { w: String(f.std) };
      const i = o[0] === 'keine' ? 0 : n;
      return { w: f.m ? o.slice(0, 2).join(', ') : aus(o, i) };
    }
    case 'referenz': {
      const z = [...(f.z || []), ...(f.zo || [])];
      if (z[0] === 'dms:benutzer') return { w: 'Lena Becker' };
      const ziel = z.find(t => T[t]);
      if (!ziel) return { w: '' };
      if (ziel === tk && f.k !== 'aendert') return { w: '' };
      const rolle = f.k === 'von' ? VON[tk] || 'haendler' : f.k;
      if (ziel === 'basis:organisation' && f.k !== 'an') return { w: aus(ORGANISATIONEN[rolle] || ORGANISATIONEN.name, n), ziel, zn: 0 };
      if (f.k === 'an') return { w: 'Lena Becker', ziel: z.includes('basis:person') ? 'basis:person' : ziel, zn: 0 };
      if (tiefe > 2) return { w: T[ziel].n, ziel, zn: 0 };
      const zn = /^(basis:person|vertraege:vertragsart|finanzen:steuerjahr)$/.test(ziel) ? n % 3 : 0;
      return { w: titel(ziel, zn, tiefe + 1), ziel, zn };
    }
  }
  return { w: '' };
}
function fuelle(tk, vorlage, n, tiefe = 0) {
  return vorlage
    .replace(/\{([^}]+)\}/g, (_, a) => {
      const [k, ...zusatz] = a.split('|'),
        f = feldVon(tk, k);
      if (!f) return '';
      let w = wert(tk, f, n, tiefe).w;
      for (const z of zusatz) {
        const [art, ...r] = z.split(':'),
          v = r.join(':');
        if (art === 'kurz' && w.length > +v) w = w.slice(0, v - 1).trim() + '…';
        if (art === 'sonst' && !w) w = v;
        if (f.t === 'datum' && (art === 'jahr' || v.includes('MM'))) w = art === 'jahr' ? w.slice(-4) : w.slice(-7).replace('.', '/');
      }
      return w;
    })
    .replace(/^[\s–›·:]+|[\s–›·:]+$/g, '')
    .replace(/ {2,}/g, ' ');
}
const titel = (tk, n = 0, tiefe = 0) => fuelle(tk, T[tk].ti, n, tiefe) || T[tk].n;

/* „Anzeigen, wenn …“: erfüllt oder der Grund, warum das Feld in diesem Beispiel fehlt */
function sichtbar(tk, regel, n) {
  if (!regel) return '';
  for (const b of regel.bedingungen) {
    if (b.art === 'merkmal') return b.merkmal === 'beruflich' ? tr('im Betrieb', 'in a business') : tr('bei Bedarf', 'when needed');
    if (b.art !== 'feld') return tr('bei bestimmten Arten', 'for certain kinds');
    const q = b.bedingung,
      f = feldVon(tk, q.feld),
      w = f ? wert(tk, f, n) : { w: '' },
      soll = q.wert?.wert;
    if (q.op === 'einerVon' && !(soll || []).includes(w.w))
      return `${tr('wenn', 'if')} ${f?.l}: ${(soll || []).slice(0, 2).join(tr(' oder ', ' or '))}`;
    if (q.op === 'ja' && w.w !== 'Ja') return `${tr('wenn', 'if')} ${f?.l}`;
    if (q.op === 'zeigtAufTyp' && ![].concat(soll).some(s => w.ziel?.endsWith(s))) {
      const namen = []
        .concat(soll)
        .map(s => T[s]?.n || T[Object.keys(T).find(t => t.endsWith(':' + s))]?.n || s)
        .join(tr(' oder ', ' or '));
      return tr(`wenn ${f?.l} auf ${namen} zeigt`, `if ${f?.l} points to ${namen}`);
    }
    if (q.op === 'groesser') return `${tr('je nach', 'depending on')} ${f?.l}`;
  }
  return '';
}
/* Was hinter einem Feld steckt, ohne Beispielwert */
function feldart(f) {
  const namen = l =>
    l
      .map(t => (t === 'dms:benutzer' ? tr('Benutzer', 'user') : T[t]?.n))
      .filter(Boolean)
      .join(', ');
  return (
    {
      text: tr('Text', 'Text'),
      langtext: tr('Längerer Text', 'Longer text'),
      formatiert: tr('Text mit Überschriften und Listen', 'Text with headings and lists'),
      datum: f.g === 'monat' ? tr('Monat und Jahr', 'Month and year') : tr('Datum', 'Date'),
      zahl: tr('Zahl', 'Number'),
      betrag: tr('Betrag', 'Amount'),
      prozent: tr('Prozent', 'Percent'),
      janein: tr('Ja oder nein', 'Yes or no'),
      zeitraum: tr('Zeitraum', 'Period'),
      passwort: tr('Passwort', 'Password'),
      zusammengesetzt: tr('Setzt Ablago selbst zusammen', 'Ablago puts this together itself'),
      tabelle: `${tr('Tabelle', 'Table')}: ${T[f.q]?.mz}`,
    }[f.t] ||
    (f.t === 'auswahl'
      ? `${tr('Auswahl', 'Choice')}: ${f.o.join(', ')}`
      : `${tr('Verweis auf', 'Link to')} ${namen([...(f.z || []), ...(f.zo || [])])}`)
  );
}

/* Kugel der Mappentypen: jede Karte ein Typ, Fäden die möglichen Verweise. Farbe trägt nur, was gewählt ist oder zum gewählten Paket gehört.
   Vier Zustände: alles, ein Paket (seine Typen vorn, Nachbarn außen), ein Typ (vorn, Nachbarn im Kreis), die eigene Auswahl. Jede Karte nennt ihr Paket mit dem Paket-Etikett.
   Ein Pfeil zeigt von der Mappe auf die, zu der sie gehört. Um einen Typ herum: oben, wozu er gehört, unten, was sich an ihn hängen lässt. */
const V = {
  p: (a, b) => a[0] * b[0] + a[1] * b[1] + a[2] * b[2],
  n: a => {
    const l = Math.hypot(...a) || 1;
    return a.map(x => x / l);
  },
  x: (a, b) => [a[1] * b[2] - a[2] * b[1], a[2] * b[0] - a[0] * b[2], a[0] * b[1] - a[1] * b[0]],
};
const drehe = (v, ax, w) => {
  const c = Math.cos(w),
    s = Math.sin(w),
    d = V.p(ax, v) * (1 - c),
    k = V.x(ax, v);
  return v.map((q, i) => q * c + k[i] * s + ax[i] * d);
};
const bogen = (a, b, t) => {
  const w = Math.acos(Math.min(1, Math.max(-1, V.p(a, b))));
  if (w < 0.001) return b;
  let ax = V.x(a, b);
  ax = Math.hypot(...ax) < 0.001 ? [0, 1, 0] : V.n(ax);
  return drehe(a, ax, w * t);
};
/* Pakete, die mit einem Paket von selbst mitkommen */
const MIT = {};
for (const p in P) {
  const s = (MIT[p] = new Set([p]));
  for (const x of s) for (const y of P[x]?.ab || []) s.add(y);
}
const KANTEN = Object.keys(T).flatMap(a => NACHBARN[a].filter(x => a < x.t).map(x => [a, x.t]));
/* Feste Plätze: Typen eines Pakets liegen als Feld beisammen, verbundene rücken etwas zueinander */
const PLATZ = (() => {
  const ids = Object.keys(T),
    O = {};
  ids.forEach((id, i) => {
    const y = 1 - (2 * (i + 0.5)) / ids.length,
      r = Math.sqrt(1 - y * y),
      a = i * 2.39996;
    O[id] = [Math.cos(a) * r, y, Math.sin(a) * r];
  });
  for (let s = 0; s < 260; s++) {
    const F = Object.fromEntries(ids.map(id => [id, [0, 0, 0]])),
      mitte = {};
    for (const id of ids) {
      const m = (mitte[T[id].p] ||= [0, 0, 0]);
      O[id].forEach((x, i) => (m[i] += x));
    }
    for (const p in mitte) mitte[p] = V.n(mitte[p]);
    for (const a of ids) {
      for (const b of ids)
        if (a !== b) {
          const d = O[a].map((x, i) => x - O[b][i]),
            q = V.p(d, d) + 0.01;
          d.forEach((x, i) => (F[a][i] += (x / q) * 0.011));
        }
      mitte[T[a].p].forEach((x, i) => (F[a][i] += (x - O[a][i]) * 0.13));
    }
    for (const [a, b] of KANTEN)
      O[a].forEach((x, i) => {
        const d = O[b][i] - x;
        F[a][i] += d * 0.008;
        F[b][i] -= d * 0.008;
      });
    for (const id of ids) O[id] = V.n(O[id].map((x, i) => x + F[id][i] * (1 - s / 300)));
  }
  return O;
})();

function kugelZeigen(mitte, rechts, st, { male, zeige }) {
  mitte.innerHTML = `<div class="buehne"><canvas></canvas><p id="satz"></p><div class="fuss"><button class="knopf" id="zurueck">${tr('Zurück', 'Back')}</button></div></div>`;
  rechts.innerHTML = '<aside aria-live="polite"></aside>';
  const buehne = mitte.querySelector('.buehne'),
    cv = mitte.querySelector('canvas'),
    cx = cv.getContext('2d'),
    seite = rechts.querySelector('aside'),
    RUHIG = matchMedia('(prefers-reduced-motion:reduce)').matches;
  const K = {},
    weg = [];
  let farbe = {},
    w = 0,
    h = 0,
    t0 = 0,
    dreh = [0, 0],
    schwung = [0, 0],
    auf = '',
    faeden = [],
    raf = 0,
    unter = '',
    gross = false;
  const eng = () => w < 620,
    modus = () => (st.liste ? 'liste' : st.typ ? 'typ' : st.paket ? 'paket' : 'alles');
  const knoten = (id, p, start, html) => {
    const e = document.createElement('div');
    e.className = 'karte';
    e.dataset.k = id;
    e.innerHTML = html;
    buehne.append(e);
    return (K[id] = { id, p, e, von: start, ist: start, ziel: start });
  };
  const kern = t =>
    `<button class="k" aria-label="${T[t].n}, ${P[T[t].p].n}">${sy(T[t].s)}<span><b${DE}>${T[t].n}</b>${paketChip(T[t].p)}</span></button>${haken(t)}`;
  const stapel = x => {
    const p = T[x.t].p,
      n = x.stapel.filter(y => WAHL.has(y.t)).length;
    return `<button class="k">${sy('boxes')}<span><b>${x.stapel.length} ${tr('Mappentypen', 'folder types')}</b>${paketChip(p)}${n ? `<small>${n} ${tr('ausgewählt', 'selected')}</small>` : kommtMit(p) ? `<small>${tr('kommen mit', 'come along')}</small>` : ''}</span></button>`;
  };
  for (const id in T) knoten(id, T[id].p, PLATZ[id], kern(id));

  /* Viele Nachbarn: je Paket zu einem Stapel zusammenfassen, bis es passt */
  function buendeln(l, grenze) {
    const g = {};
    for (const x of l) (g[(x.g = T[x.t].p + (modus() === 'typ' ? (x.hin.length ? '|auf' : '|an') : ''))] ||= []).push(x);
    let aus = l.map(x => ({ id: x.t, ...x }));
    for (const [p, xs] of Object.entries(g).sort((a, b) => b[1].length - a[1].length)) {
      if (aus.length <= grenze || xs.length < 2) break;
      if (p === auf) continue;
      aus = aus.filter(x => x.g !== p || x.stapel);
      aus.push({ id: '*' + p, t: xs[0].t, stapel: xs, hin: xs.flatMap(y => y.hin), her: xs.flatMap(y => y.her) });
    }
    return aus;
  }

  const satzTyp = () => {
    const N = NACHBARN[st.typ],
      o = N.some(x => x.hin.length),
      u = N.some(x => !x.hin.length),
      n = tr(`„${T[st.typ].n}“`, `“${T[st.typ].n}”`);
    return o && u
      ? tr(`Oben: wozu ${n} gehört. Unten: was du daran hängen kannst.`, `Above: what ${n} belongs to. Below: what you can attach to it.`)
      : o
        ? tr(`Die Pfeile zeigen, wozu ${n} gehört.`, `The arrows show what ${n} belongs to.`)
        : u
          ? tr(`Das alles kannst du an ${n} hängen.`, `You can attach all of this to ${n}.`)
          : tr(`${n} steht für sich.`, `${n} stands on its own.`);
  };
  function stell() {
    for (const id in K) {
      if (id[0] === '*') {
        K[id].e.remove();
        delete K[id];
      } else Object.assign(K[id], { von: K[id].ist, ring: 0 });
    }
    faeden = [];
    const m = modus(),
      rx = halb()[0],
      ry = halb()[1];
    /* angesehene Drehung in die Plätze einrechnen, damit nichts springt */
    for (const id in K) K[id].von = K[id].ist = blick(K[id].ist);
    dreh = [0, 0];
    schwung = [0, 0];
    if (m === 'alles') for (const id in K) K[id].ziel = PLATZ[id];
    else {
      const eigen = m === 'liste' ? [...WAHL] : m === 'typ' ? [st.typ] : Object.keys(T).filter(t => T[t].p === st.paket),
        B = [];
      let nb;
      if (m === 'liste') nb = [];
      else if (m === 'typ') nb = NACHBARN[st.typ].map(x => ({ ...x }));
      else {
        const z = {};
        for (const a of eigen)
          for (const x of NACHBARN[a])
            if (T[x.t].p !== st.paket) {
              const y = (z[x.t] ||= { t: x.t, hin: [], her: [] });
              y.hin.push(...x.hin);
              y.her.push(...x.her);
            }
        nb = Object.values(z);
      }
      nb = buendeln(nb, Math.max(4, (eng() ? 9 : 14) - (eigen.length - 1) * (eng() ? 0.6 : 0.45)));
      const reihe = [...new Set(Object.values(T).map(t => t.p))];
      nb.sort((a, b) => reihe.indexOf(T[a.t].p) - reihe.indexOf(T[b.t].p));
      for (const x of nb)
        if (x.stapel) {
          const p = T[x.t].p;
          knoten(x.id, p, K[x.t].ist, stapel(x)).x = x;
        }
      eigen.forEach((id, i) => {
        const k = K[id],
          a = (i * 2 * Math.PI) / eigen.length - 2.2,
          r = eigen.length === 1 ? 0 : m === 'liste' ? 0.6 : 0.36;
        k.ring = 1;
        k.e.innerHTML = kern(id);
        B.push({ k, x: Math.cos(a) * r * rx, y: Math.sin(a) * r * ry });
      });
      const oben = nb.filter(x => x.hin.length),
        unten = nb.filter(x => !x.hin.length),
        teil = !unten.length ? 1 : !oben.length ? 0 : Math.max(0.3, Math.min(0.7, oben.length / nb.length));
      const winkel = (x, i) => {
        if (m !== 'typ') return (i * 2 * Math.PI) / nb.length - 2.6;
        const auf = x.hin.length,
          l = auf ? oben : unten,
          s = (auf ? teil : 1 - teil) * 2 * Math.PI,
          d = (l.indexOf(x) + 0.5) / l.length - 0.5;
        return auf ? d * s - Math.PI / 2 : Math.PI / 2 - d * s;
      };
      nb.forEach((x, i) => {
        const k = K[x.id],
          a = winkel(x, i);
        k.ring = 2;
        if (!x.stapel) k.e.innerHTML = kern(x.t);
        B.push({ k, x: Math.cos(a) * 0.8 * rx, y: Math.sin(a) * 0.8 * ry });
        const ziele = x.stapel || [x];
        for (const a2 of eigen) {
          const d = ziele.map(z => NACHBARN[a2].find(y => y.t === z.t)).filter(Boolean);
          if (d.length) faeden.push([a2, x.id, d.some(y => y.hin.length), d.some(y => y.her.length)]);
        }
      });
      if (m !== 'typ')
        for (const [a, b] of KANTEN)
          if (eigen.includes(a) && eigen.includes(b)) {
            const y = NACHBARN[a].find(y => y.t === b);
            faeden.push([a, b, y.hin.length > 0, y.her.length > 0]);
          }
      for (const { k } of B) {
        k.e.className = `karte ring${k.ring}${m === 'typ' && k.ring === 1 ? ' wahl' : ''}${m !== 'liste' && k.p === st.paket ? ' eigen' : ''}${k.id[0] === '*' ? ' stapel' : ''}`;
        k.e.style.transform = 'none';
      }
      for (const b of B) {
        b.k.bw = b.k.e.offsetWidth / 2;
        b.k.bh = b.k.e.offsetHeight / 2;
        b.w = b.k.e.offsetWidth / 2 + (eng() ? 5 : 12);
        b.h = b.k.e.offsetHeight / 2 + (eng() ? 6 : 13);
      }
      const fest = m === 'typ' ? B[0] : null;
      for (let s = 0; s < 400; s++) {
        for (const a of B)
          for (const b of B)
            if (a !== b) {
              const ox = a.w + b.w - Math.abs(a.x - b.x),
                oy = a.h + b.h - Math.abs(a.y - b.y);
              if (ox <= 0 || oy <= 0) continue;
              const quer = ox < oy * 1.4,
                d = ((quer ? ox : oy) / 2) * 0.6,
                v = (quer ? a.x - b.x || 1 : a.y - b.y || 1) < 0 ? -1 : 1;
              if (a !== fest) a[quer ? 'x' : 'y'] += v * d;
              if (b !== fest) b[quer ? 'x' : 'y'] -= v * d;
            }
        for (const b of B)
          if (b !== fest) {
            const l = Math.hypot(b.x / rx, b.y / ry);
            if (l > 0.97) {
              b.x *= 0.97 / l;
              b.y *= 0.97 / l;
            }
            b.x = Math.max(b.w - w / 2, Math.min(w / 2 - b.w, b.x));
          }
      }
      for (const b of B) {
        const x = b.x / rx,
          y = b.y / ry;
        b.k.ziel = V.n([x, y, Math.sqrt(Math.max(0.02, 1 - x * x - y * y))]);
      }
      for (const id in K)
        if (!K[id].ring) {
          const z = K[id].ist,
            tief = Math.min(-0.25, z[2]);
          K[id].ziel = V.n([z[0], z[1], tief - 0.3]);
        }
    }
    for (const id in K) {
      const k = K[id];
      if (!k.ring) {
        k.e.innerHTML = kern(id);
        k.e.className = 'karte';
      }
    }
    mitte.querySelector('#satz').innerHTML =
      m === 'alles'
        ? tr(
            'Alle Mappentypen. Was zu einem Paket gehört, liegt beieinander. Ziehen dreht die Kugel.',
            'All folder types. What belongs to one package sits together. Drag to turn the globe.',
          )
        : m === 'typ'
          ? satzTyp()
          : m === 'liste'
            ? tr(
                'So hängt deine Auswahl zusammen. Ein Pfeil heißt: gehört zu.',
                'This is how your selection fits together. An arrow means: belongs to.',
              )
            : tr(
                `In der Mitte die Mappentypen aus ${P[st.paket].n}. Ein Pfeil heißt: gehört zu.`,
                `In the middle, the folder types of ${P[st.paket].n}. An arrow means: belongs to.`,
              );
    mitte.querySelector('#zurueck').hidden = m === 'alles' && !weg.length;
    zaehlen();
    t0 = performance.now();
    panel();
    los();
  }

  /* Halbe Breite und Höhe des Felds, in dem die Karten liegen: immer ganz auf der Bühne, aber nicht viel länger als deren kurze Seite */
  const halb = () => [Math.min(w * (eng() ? 0.47 : 0.455), Math.max(h * 0.75, 520)), Math.min(h * (eng() ? 0.4 : 0.41), w * 0.75)],
    /* Die Kugel dahinter ist immer rund und trägt alle Karten; auf breiter Bühne ragt sie oben und unten hinaus, auf hoher an den Seiten */
    rund = () => Math.max(...halb()) + (eng() ? 0 : 8),
    mittelpunkt = () => [w / 2, h / 2 + (eng() ? 4 : 2)];
  const blick = v => drehe(drehe(v, [0, 1, 0], dreh[0]), [1, 0, 0], dreh[1]);
  function mal(jetzt) {
    raf = 0;
    const t = RUHIG ? 1 : Math.min(1, (jetzt - t0) / 900),
      e = t < 0.5 ? 4 * t ** 3 : 1 - (2 - 2 * t) ** 3 / 2,
      [rx, ry] = halb(),
      R = rund(),
      [mx, my] = mittelpunkt(),
      m = modus();
    const q = Math.min(2, devicePixelRatio || 1);
    if (cv.width !== ((w * q) | 0) || cv.height !== ((h * q) | 0)) {
      cv.width = w * q;
      cv.height = h * q;
    }
    cx.setTransform(q, 0, 0, q, 0, 0);
    cx.clearRect(0, 0, w, h);
    const pr = v => [mx + v[0] * rx, my + v[1] * ry, v[2]],
      netz = v => [mx + v[0] * R, my + v[1] * R, v[2]];
    const g = cx.createRadialGradient(mx - R * 0.3, my - R * 0.3, R * 0.1, mx, my, R * 1.1);
    g.addColorStop(0, farbe.flaeche);
    g.addColorStop(1, farbe.senke);
    cx.fillStyle = g;
    cx.beginPath();
    cx.arc(mx, my, R, 0, 7);
    cx.fill();
    cx.lineWidth = 1;
    for (let i = 0; i < 12; i++) {
      let vor = null;
      for (let j = 0; j <= 48; j++) {
        const a = (j * Math.PI) / 24,
          b = i < 7 ? ((i + 1) * Math.PI) / 8 : ((i - 7) * Math.PI) / 5,
          v =
            i < 7
              ? [Math.cos(a) * Math.sin(b), Math.cos(b), Math.sin(a) * Math.sin(b)]
              : [Math.sin(a) * Math.cos(b), Math.cos(a), Math.sin(a) * Math.sin(b)],
          s = netz(blick(v));
        if (vor) {
          cx.strokeStyle = farbe.linie;
          cx.globalAlpha = s[2] > 0 ? 0.8 : 0.3;
          cx.beginPath();
          cx.moveTo(vor[0], vor[1]);
          cx.lineTo(s[0], s[1]);
          cx.stroke();
        }
        vor = s;
      }
    }
    for (const id in K) {
      const k = K[id];
      k.ist = t < 1 ? bogen(k.von, k.ziel, e) : k.ziel;
      k.s = pr(blick(k.ist));
    }
    cx.globalAlpha = 1;
    const linie = (a, b, c = 0.12) => {
      cx.beginPath();
      cx.moveTo(a.s[0], a.s[1]);
      const x = (a.s[0] + b.s[0]) / 2,
        y = (a.s[1] + b.s[1]) / 2;
      cx.quadraticCurveTo(x - (b.s[1] - a.s[1]) * c, y + (b.s[0] - a.s[0]) * c, b.s[0], b.s[1]);
      cx.stroke();
    };
    /* Pfeilspitze dort, wo die Linie den Rand der Karte trifft */
    const spitze = (a, b, c = 0.12) => {
      const [x0, y0] = a.s,
        [x2, y2] = b.s,
        x1 = (x0 + x2) / 2 - (y2 - y0) * c,
        y1 = (y0 + y2) / 2 + (x2 - x0) * c,
        q = t => [(1 - t) ** 2 * x0 + 2 * t * (1 - t) * x1 + t * t * x2, (1 - t) ** 2 * y0 + 2 * t * (1 - t) * y1 + t * t * y2];
      let t = 1;
      while (t > 0.1) {
        const [x, y] = q(t);
        if (Math.abs(x - x2) > b.bw + 2 || Math.abs(y - y2) > b.bh + 2) break;
        t -= 0.01;
      }
      const [x, y] = q(t),
        [u, v] = q(Math.max(0, t - 0.06)),
        w = Math.atan2(y - v, x - u);
      cx.beginPath();
      cx.moveTo(x, y);
      for (const s of [-0.42, 0.42]) cx.lineTo(x - Math.cos(w + s) * 11, y - Math.sin(w + s) * 11);
      cx.closePath();
      cx.fillStyle = cx.strokeStyle;
      cx.fill();
    };
    cx.lineCap = 'round';
    if (m === 'alles')
      for (const [a, b] of KANTEN) {
        const hell = a === unter || b === unter,
          z = Math.min(K[a].s[2], K[b].s[2]);
        if (!hell && z < -0.1) continue;
        cx.lineWidth = hell ? 2 : 1;
        cx.globalAlpha = hell ? 1 : 0.14 + z * 0.2;
        cx.strokeStyle = hell ? farbe.akzent : farbe.leise;
        linie(K[a], K[b]);
      }
    else
      for (const [a, b, hin, her] of faeden) {
        const hell = !unter || a === unter || b === unter || !K[unter]?.ring,
          innen = K[b].ring === 1;
        cx.lineWidth = 1.6;
        cx.globalAlpha = (hell ? 1 : 0.2) * Math.max(0.2, e);
        cx.strokeStyle = innen || (unter && hell) ? farbe.akzent : farbe.leise;
        linie(K[a], K[b]);
        if (hin) spitze(K[a], K[b]);
        if (her) spitze(K[b], K[a], -0.12);
      }
    cx.globalAlpha = 1;
    for (const id in K) {
      const k = K[id],
        z = k.s[2],
        nah = k.ring || (m === 'alles' && z > (eng() ? 0.55 : 0.42));
      let s = k.ring ? 1 : m === 'alles' ? 0.62 + 0.38 * Math.max(0, z) : 0.55;
      if (eng() && !k.ring) s *= 0.85;
      k.e.classList.toggle('nur', !nah);
      k.e.style.transform = `translate(-50%,-50%) translate(${k.s[0].toFixed(1)}px,${k.s[1].toFixed(1)}px) scale(${s.toFixed(3)})`;
      k.e.style.opacity = (k.ring ? Math.max(0.3, 1 + Math.min(0, z)) : m === 'alles' ? Math.max(0.16, 0.55 + z * 0.6) : 0.16).toFixed(2);
      k.e.style.zIndex = Math.round(z * 100) + (k.ring ? 300 : 101);
      const an = k.ring || (m === 'alles' && z > 0);
      k.e.inert = !an;
      k.e.style.pointerEvents = an ? 'auto' : 'none';
    }
    if (!zieht && Math.abs(schwung[0]) + Math.abs(schwung[1]) > 0.0004) {
      dreh[0] += schwung[0];
      dreh[1] = Math.max(-1.2, Math.min(1.2, dreh[1] + schwung[1]));
      schwung = schwung.map(x => x * 0.94);
      los();
    }
    if (t < 1) los();
  }
  const los = () => {
    raf ||= requestAnimationFrame(mal);
  };

  /* Rechte Spalte: dasselbe als Liste, auch ohne Maus und Bild */
  const zeile = (t, klein) =>
    `<li><button data-t="${t}">${sy(T[t].s)}<span><span${DE}>${T[t].n}</span><small>${klein}</small></span></button>${haken(t)}</li>`;
  const paketZeile = (p, klein) =>
    `<li><a href="${HIN}paket/${p}/">${sy(P[p].s)}<span><span${DE}>${P[p].n}</span><small>${klein}</small></span></a></li>`;
  const zusammen = l => (l.length < 2 ? l.join('') : `${l.slice(0, -1).join(', ')} ${tr('und', 'and')} ${l.at(-1)}`);
  function paketliste() {
    const g = {};
    for (const t of WAHL) (g[T[t].p] ||= []).push(t);
    const direkt = Object.keys(g),
      mit = [...new Set(direkt.flatMap(p => [...MIT[p]]))].filter(p => !g[p]);
    if (!direkt.length)
      return `<h2>${tr('Meine Auswahl', 'My selection')}</h2><p>${tr('Noch nichts ausgewählt. Setze bei einem Mappentyp den Haken, wenn du ihn brauchst.', 'Nothing selected yet. Tick a folder type if you need it.')}</p>`;
    return (
      `<h2>${tr('Deine Paketliste', 'Your package list')}</h2><p>${tr(`Mit ${direkt.length === 1 ? 'diesem Paket' : `diesen ${direkt.length} Paketen`} hast du alles, was du ausgewählt hast. Ein Klick führt zum Paket, dort installierst du es.`, `${direkt.length === 1 ? 'This package gives' : `These ${direkt.length} packages give`} you everything you selected. Click a package to go to its page and install it.`)}</p><ul>${direkt
        .map(p => {
          const dazu = Object.keys(T)
            .filter(t => T[t].p === p && !WAHL.has(t))
            .map(t => T[t].n);
          return paketZeile(
            p,
            `${tr('für', 'for')} ${zusammen(g[p].map(t => T[t].n))}${dazu.length ? `, ${tr('dazu', 'plus')} ${zusammen(dazu)}` : ''}`,
          );
        })
        .join('')}</ul>` +
      (mit.length
        ? `<h3>${tr('Kommt von selbst mit', 'Comes along by itself')}</h3><ul>${mit.map(p => paketZeile(p, `${tr('wird gebraucht von', 'needed by')} ${zusammen(direkt.filter(d => MIT[d].has(p)).map(d => P[d].n))}`)).join('')}</ul>`
        : '') +
      `<h3>${tr('Deine Auswahl', 'Your selection')}</h3><ul>${[...WAHL].map(t => zeile(t, P[T[t].p].n)).join('')}</ul>`
    );
  }
  function panel() {
    const m = modus();
    let html;
    if (m === 'liste') html = paketliste();
    else if (m === 'alles')
      html = `<h2>${Object.keys(T).length} ${tr('Mappentypen in', 'folder types in')} ${new Set(Object.values(T).map(t => t.p)).size} ${tr('Paketen', 'packages')}</h2><p>${tr('Wähle ein Paket oder tippe einen Mappentyp an. Setze den Haken bei allem, was du brauchst. Daraus entsteht deine Paketliste.', 'Pick a package or tap a folder type. Tick everything you need. This becomes your package list.')}</p><h3>${tr('Am besten vernetzt', 'Best connected')}</h3><ul>${Object.keys(
        T,
      )
        .sort((a, b) => NACHBARN[b].length - NACHBARN[a].length)
        .slice(0, 7)
        .map(t => zeile(t, `${tr('mit', 'with')} ${NACHBARN[t].length} ${tr('anderen, Paket', 'others, package')} ${P[T[t].p].n}`))
        .join('')}</ul>`;
    else if (m === 'paket') {
      const p = P[st.paket],
        ty = Object.keys(T).filter(t => T[t].p === st.paket);
      html = `<h2${DE}>${p.n}</h2><p${DE}>${p.b}</p><p class="wege"><button class="knopf" data-v>${tr('Mappen ansehen', 'Look at the folders')}</button><a href="${HIN}paket/${st.paket}/">${tr('Zur Paketseite', 'Package page')}</a></p><h3>${tr('Mappentypen', 'Folder types')}</h3><ul>${ty.map(t => zeile(t, `${T[t].fe.length} ${tr('Felder', 'fields')}${NACHBARN[t].length ? tr(`, verbindet sich mit ${NACHBARN[t].length} anderen`, `, connects with ${NACHBARN[t].length} others`) : ''}`)).join('')}</ul>`;
    } else {
      const M = T[st.typ],
        N = NACHBARN[st.typ],
        fremd = t => (T[t].p !== M.p ? ` · ${P[T[t].p].n}` : '');
      html =
        `${paketChip(M.p)}<h2${DE}>${M.n}</h2>${haken(st.typ, tr('Brauche ich', 'I need this'))}<p${DE}>${M.b}</p><button class="knopf" data-v>${tr('Beispielmappe ansehen', 'Look at an example folder')}</button>` +
        [
          [tr('Gehört zu', 'Belongs to'), 'hin'],
          [tr('Kannst du dranhängen', 'You can attach'), 'her'],
        ]
          .map(([u, a]) => {
            const l = N.filter(x => x[a].length);
            return l.length
              ? `<h3>${u}</h3><ul>${l.map(x => zeile(x.t, `${tr('Feld', 'Field')} ${x[a].map(f => `„${f.l}“`).join(', ')}${fremd(x.t)}`)).join('')}</ul>`
              : '';
          })
          .join('');
      if (!N.length)
        html += `<p>${tr('Dieser Mappentyp steht für sich, das Paket sieht keine Verweise vor.', 'This folder type stands on its own; the package has no links for it.')}</p>`;
    }
    seite.innerHTML = `<button class="knopf" id="mehr">${gross ? tr('Weniger', 'Less') : tr('Mehr', 'More')}</button>${html}`;
    seite.classList.toggle('gross', gross);
    seite.scrollTop = 0;
  }
  const merke = () => weg.push([st.paket, st.typ, st.liste]);
  /* Haken setzen, ohne dass sich die Kugel neu ordnet; nur in der Paketliste fällt Abgewähltes heraus */
  const um = t => {
    hakenUm(t);
    if (st.liste) stell();
    else for (const id in K) if (K[id].x) K[id].e.innerHTML = stapel(K[id].x);
  };
  /* Woandershin: Zustand ändern, Kugel neu ordnen, links und oben nachziehen */
  st.geh = neu => {
    merke();
    auf = '';
    gross = !!neu.liste && eng();
    Object.assign(st, neu);
    stell();
    male();
  };
  const waehle = t => st.geh({ liste: false, typ: t, paket: T[t].p, n: 0, reg: 0 });
  seite.onclick = e => {
    const b = e.target.closest('button');
    if (!b) return;
    if (b.dataset.w) um(b.dataset.w);
    else if (b.id === 'mehr') {
      gross = !gross;
      panel();
    } else if ('v' in b.dataset) {
      zeige('beispiel');
    } else if (b.dataset.t) waehle(b.dataset.t);
  };
  mitte.querySelector('#zurueck').onclick = () => {
    const z = weg.pop() || ['', '', false];
    [st.paket, st.typ, st.liste] = z;
    auf = '';
    stell();
    male();
  };
  let zieht = null,
    bewegt = 0;
  const runter = e => {
    zieht = [e.clientX, e.clientY];
    bewegt = 0;
    schwung = [0, 0];
  };
  const zieh = e => {
    if (!zieht) return;
    const dx = e.clientX - zieht[0],
      dy = e.clientY - zieht[1];
    bewegt += Math.abs(dx) + Math.abs(dy);
    schwung = [dx * 0.005, -dy * 0.005];
    dreh[0] += schwung[0];
    dreh[1] = Math.max(-1.2, Math.min(1.2, dreh[1] + schwung[1]));
    zieht = [e.clientX, e.clientY];
    los();
  };
  const hoch = () => {
    if (zieht) {
      zieht = null;
      los();
    }
  };
  buehne.addEventListener('pointerdown', runter);
  addEventListener('pointermove', zieh);
  addEventListener('pointerup', hoch);
  addEventListener('pointercancel', hoch);
  buehne.addEventListener('pointerover', e => {
    const k = (e.pointerType === 'mouse' && e.target.closest('.karte')?.dataset.k) || '';
    if (k !== unter) {
      unter = k;
      los();
    }
  });
  buehne.addEventListener('focusin', e => {
    const k = e.target.closest('.karte');
    if (k) {
      unter = k.dataset.k;
      los();
    }
  });
  buehne.addEventListener('focusout', () => {
    unter = '';
    los();
  });
  buehne.addEventListener('click', e => {
    const b = e.target.closest('.karte');
    if (!b || bewegt > 8) return;
    const h = e.target.closest('.hk');
    if (h) return um(h.dataset.w);
    const k = b.dataset.k;
    unter = '';
    if (k[0] === '*') {
      auf = k.slice(1);
      stell();
    } else if (k === st.typ) zeige('beispiel');
    else waehle(k);
  });
  const farben = () => {
    const g = document.createElement('i');
    buehne.append(g);
    for (const n of ['akzent', 'leise', 'linie', 'flaeche', 'senke']) {
      g.style.color = `var(--${n})`;
      farbe[n] = getComputedStyle(g).color;
    }
    g.remove();
    los();
  };
  farben();
  const mq = matchMedia('(prefers-color-scheme:dark)'),
    mo = new MutationObserver(farben);
  mq.addEventListener('change', farben);
  mo.observe(document.documentElement, { attributes: true });
  const ro = new ResizeObserver(() => {
    w = buehne.clientWidth;
    h = buehne.clientHeight;
    buehne.classList.toggle('eng', eng());
    if (w && h) stell();
  });
  ro.observe(buehne);
  return () => {
    cancelAnimationFrame(raf);
    raf = -1;
    ro.disconnect();
    mo.disconnect();
    mq.removeEventListener('change', farben);
    removeEventListener('pointermove', zieh);
    removeEventListener('pointerup', hoch);
    removeEventListener('pointercancel', hoch);
  };
}

/* Suche in der Leiste: findet Pakete und Mappentypen, auch über ihre Felder und über Unterlagen, die Ablago dafür erkennt.
   Pakete ohne eigene Mappentypen (W) stehen nicht auf der Kugel; ihr Treffer führt auf die Paketseite.
   Das Feld kommt aus der Basis-App, die Trefferliste darunter von hier (Combobox: Pfeiltasten, Eingabetaste, Esc). */
const glatt = s =>
  String(s || '')
    .toLowerCase()
    .replace(/ß/g, 'ss')
    .normalize('NFD')
    .replace(/[\u0300-\u036f]/g, '');
const MIT_TYPEN = Object.keys(P).filter(p => Object.values(T).some(t => t.p === p));
const NUR = { mz: tr('Mehrzahl', 'Plural'), paket: tr('Paket', 'Package'), text: tr('Beschreibung', 'Description') };
const VERZEICHNIS = [
  ...MIT_TYPEN.map(p => ({ p, name: P[p].n, orte: [[NUR.text, [P[p].b]]] })),
  ...Object.keys(W).map(p => ({ p, seite: true, name: W[p].n, orte: [[NUR.text, [W[p].b]]] })),
  ...Object.keys(T).map(t => ({
    p: T[t].p,
    t,
    name: T[t].n,
    orte: [
      [NUR.mz, [T[t].mz]],
      [tr('Unterlage', 'Document'), T[t].d],
      [tr('Feld', 'Field'), T[t].fe.map(f => f.l)],
      [NUR.paket, [P[T[t].p].n]],
      [NUR.text, [T[t].b]],
    ],
  })),
].map(x => ({ ...x, glatt: glatt(x.name), orte: x.orte.map(([ort, texte]) => [ort, texte.filter(Boolean).map(w => [w, glatt(w)])]) }));

/* Jedes Wort muss vorkommen; je näher am Namen, desto weiter oben. grund nennt, wo es steht, wenn der Name es nicht verrät */
function finde(eingabe) {
  const worte = glatt(eingabe).split(/\s+/).filter(Boolean);
  if (!worte.length) return [];
  const aus = [];
  for (const x of VERZEICHNIS) {
    let punkte = 0,
      grund = '';
    const passt = worte.every(w => {
      const i = x.glatt.indexOf(w);
      if (i >= 0) {
        punkte += i === 0 ? 0 : /\W/.test(x.glatt[i - 1]) ? 1 : 2;
        return true;
      }
      for (const [n, [ort, texte]] of x.orte.entries()) {
        const f = texte.find(y => y[1].includes(w));
        if (!f) continue;
        punkte += 4 + n;
        /* Mehrzahl und Paket erklären sich selbst, eine Beschreibung spricht für sich */
        if (ort !== NUR.mz && ort !== NUR.paket) grund ||= ort === NUR.text ? f[0] : `${ort}: ${f[0]}`;
        return true;
      }
      return false;
    });
    if (passt) aus.push({ ...x, punkte, grund });
  }
  /* Bei Gleichstand das Hauptpaket vor seinen Ergänzungen (Punkt in der Id), z. B. Texterkennung vor ihren Zusatzsprachen */
  return aus.sort((a, b) => a.punkte - b.punkte || a.p.includes('.') - b.p.includes('.') || a.name.localeCompare(b.name, 'de'));
}

/* feld(): das Eingabefeld der Leiste; gehe(treffer): dorthin wechseln; leere(): Suche beenden */
function trefferliste(kasten, { feld, gehe, leere }) {
  let liste = [],
    wahl = -1;
  const zeig = i => {
    wahl = i;
    kasten.querySelectorAll('[role=option]').forEach((o, n) => {
      o.setAttribute('aria-selected', n === i);
      if (n === i) o.scrollIntoView({ block: 'nearest' });
    });
    if (i >= 0) feld().setAttribute('aria-activedescendant', `treffer-${i}`);
    else feld().removeAttribute('aria-activedescendant');
  };
  const zu = () => {
    kasten.hidden = true;
    feld()?.setAttribute('aria-expanded', 'false');
    feld()?.removeAttribute('aria-activedescendant');
  };
  const nimm = i => {
    const x = liste[i];
    if (!x) return;
    zu();
    leere();
    gehe(x);
  };
  const auf = eingabe => {
    const f = feld();
    f.setAttribute('role', 'combobox');
    f.setAttribute('aria-autocomplete', 'list');
    f.setAttribute('aria-controls', 'trefferliste');
    if (!eingabe.trim()) return zu();
    const alle = finde(eingabe);
    /* Die Gruppe mit dem besten Treffer steht oben */
    const pakete = alle.filter(x => !x.t).slice(0, 6),
      typen = alle.filter(x => x.t).slice(0, 12);
    const gruppen = [
      [tr('Pakete', 'Packages'), pakete],
      [tr('Mappentypen', 'Folder types'), typen],
    ].sort((a, b) => (a[1][0]?.punkte ?? 99) - (b[1][0]?.punkte ?? 99));
    liste = gruppen.flatMap(g => g[1]);
    const zeile = (x, i) =>
      `<li role="option" id="treffer-${i}" data-i="${i}">${sy(x.t ? T[x.t].s : (x.seite ? W : P)[x.p].s)}<span><b${DE}>${x.name}</b>${x.grund ? `<small${DE}>${x.grund}</small>` : ''}</span>${x.t ? paketChip(x.p) : x.seite ? `<span class="chip">${tr('Paketseite', 'Package page')}</span>` : ''}</li>`;
    const gruppe = (name, xs, ab) =>
      xs.length
        ? `<ul role="group" aria-label="${name}"><li role="presentation" class="kopf">${name}</li>${xs.map((x, i) => zeile(x, ab + i)).join('')}</ul>`
        : '';
    kasten.innerHTML = `<p role="status">${
      liste.length
        ? ''
        : tr(
            'Nichts gefunden. Suche nach einem Mappentyp, einer Unterlage oder einem Paket.',
            'Nothing found. Try a folder type, a document or a package.',
          )
    }</p><div role="listbox" id="trefferliste" aria-label="${tr('Treffer', 'Results')}">${gruppen.map(([name, xs], i) => gruppe(name, xs, i ? gruppen[0][1].length : 0)).join('')}</div>`;
    const r = f.closest('.ba-appbar__field').getBoundingClientRect(),
      a = kasten.offsetParent?.getBoundingClientRect() || platz.getBoundingClientRect();
    Object.assign(kasten.style, { left: `${r.left - a.left}px`, top: `${r.bottom - a.top + 6}px`, width: `${r.width}px` });
    kasten.hidden = false;
    f.setAttribute('aria-expanded', 'true');
    zeig(liste.length ? 0 : -1);
  };
  kasten.addEventListener('pointerdown', e => e.preventDefault());
  kasten.addEventListener('click', e => {
    const o = e.target.closest('[role=option]');
    if (o) nimm(+o.dataset.i);
  });
  wurzel.addEventListener('keydown', e => {
    if (e.target !== feld()) {
      /* „/“ springt nur in die Suche, wenn man nicht gerade schreibt oder auswählt; das Fenster sieht von hier aus nur die ganze Fläche */
      if (e.key === '/' && e.target.closest('input, select')) e.stopPropagation();
      return;
    }
    if (e.key === '/') e.stopPropagation();
    if (kasten.hidden || !liste.length) return;
    if (e.key === 'ArrowDown') zeig((wahl + 1) % liste.length);
    else if (e.key === 'ArrowUp') zeig((wahl - 1 + liste.length) % liste.length);
    else return;
    e.preventDefault();
  });
  wurzel.addEventListener('focusout', e => {
    if (e.target === feld()) zu();
  });
  wurzel.addEventListener('focusin', e => {
    if (e.target === feld() && e.target.value) auf(e.target.value);
  });
  return { auf, zu, nimm: () => kasten.hidden || nimm(wahl) };
}

/* Gemeinsamer Zustand; links immer die Pakete, daneben Beispielmappe oder Verbindungen */
const ANFANG = P.haus ? 'haus' : Object.values(T)[0].p;
const stand = { paket: ANFANG, typ: '', n: 0, reg: 0, werte: true, liste: false };
let ansicht = '',
  gesucht = '',
  ende = () => {};
wurzel.innerHTML = `<link rel="stylesheet" href="${platz.dataset.stil}"><slot></slot><div class="app"></div><div id="treffer" hidden></div>`;
const app = wurzel.querySelector('.app');
const suche = trefferliste(wurzel.getElementById('treffer'), {
  feld: () => app.querySelector('.ba-appbar__field input'),
  gehe: x => {
    if (x.seite) return void (location.href = `${HIN}paket/${x.p}/`);
    stand.geh({ paket: x.p, typ: x.t || '', n: 0, reg: 0, liste: false });
    if (ansicht === 'beispiel' && innerWidth <= 900) app.querySelector(x.t ? '.mappe' : '.liste').scrollIntoView();
  },
  leere: () => {
    sucheNach('');
    app.querySelector('.ba-appbar__field input').blur();
  },
});
const sucheNach = x => {
  gesucht = x;
  rahmen();
  suche.auf(x);
};
/* Leiste und Spalten aus der Basis-App; ruft sich bei jeder Änderung neu auf, der Inhalt der Spalten bleibt dabei stehen */
function rahmen() {
  const n = WAHL.size;
  window.ABLAGO_OBERFLAECHE(app, {
    en: EN,
    ansicht,
    name: tr('Ablago-Universum', 'Ablago universe'),
    zeichen: sy('boxes'),
    ansichten: [
      { id: 'verbindungen', name: tr('Verbindungen', 'Connections') },
      { id: 'beispiel', name: tr('Beispielmappe', 'Example folder') },
    ],
    spalten: [tr('Pakete', 'Packages'), ansicht === 'beispiel' ? tr('Beispielmappe', 'Example folder') : tr('Einzelheiten', 'Details')],
    /* Was sich rechts neu öffnet, klappt die Spalte wieder auf. An der Kugel nur die Paketliste: Wer sie groß haben will, soll sich ungestört durchklicken. */
    offen: ansicht === 'beispiel' ? stand.typ : stand.liste ? 'liste' : undefined,
    suche: {
      value: gesucht,
      onChange: sucheNach,
      onEnter: () => suche.nimm(),
      label: tr('Pakete und Mappentypen suchen', 'Search packages and folder types'),
      placeholder: tr('Pakete, Mappentypen, Unterlagen suchen …', 'Search packages, folder types, documents …'),
    },
    auswahl: n &&
      !stand.liste && {
        text: `${innerWidth <= 600 ? tr('Auswahl', 'Selection') : tr('Meine Auswahl', 'My selection')} (${n})`,
        zeige: () => {
          if (ansicht === 'verbindungen') return stand.geh({ liste: true });
          stand.liste = true;
          zeige('verbindungen');
        },
      },
  });
}
let leiste;
function pakete() {
  leiste = wurzel.getElementById('pakete');
  leiste.innerHTML =
    `<h2>${tr('Pakete', 'Packages')}</h2><button data-p="" id="alle">${sy('boxes')}<span>${tr('Alle Pakete', 'All packages')}</span></button>` +
    MIT_TYPEN.sort((a, b) => P[a].n.localeCompare(P[b].n, 'de'))
      .map(
        k =>
          `<button data-p="${k}">${sy(P[k].s)}<span${DE}>${P[k].n}</span><small>${Object.values(T).filter(t => t.p === k).length}</small></button>`,
      )
      .join('');
  leiste.onclick = e => {
    const b = e.target.closest('button');
    if (b) stand.geh({ paket: b.dataset.p, typ: '', n: 0, reg: 0, liste: false });
  };
}
const male = () => {
  rahmen();
  wurzel.getElementById('alle').hidden = ansicht === 'beispiel';
  for (const b of leiste.querySelectorAll('button')) {
    const an = !stand.liste && b.dataset.p === stand.paket;
    if (an && b.getAttribute('aria-current') !== 'true') leiste.scrollTo({ left: b.offsetLeft - 60 });
    b.setAttribute('aria-current', an);
  }
};
/* Links je Paket, wie viele seiner Mappentypen abgehakt sind */
zaehlen = () => {
  for (const b of leiste.querySelectorAll('button[data-p]:not(#alle)')) {
    const l = Object.keys(T).filter(t => T[t].p === b.dataset.p),
      n = l.filter(t => WAHL.has(t)).length;
    b.lastChild.innerHTML = n
      ? `${n} ${tr('von', 'of')} ${l.length}`
      : kommtMit(b.dataset.p)
        ? `<svg class="sy" viewBox="0 0 24 24" role="img" aria-label="${tr('kommt automatisch mit', 'comes along automatically')}"><path d="M5 12.5l4.5 4.5L19 7.5"/></svg>`
        : l.length;
    b.lastChild.className = n ? 'an' : '';
  }
  rahmen();
};
const zeige = a => {
  if (location.hash.slice(1) === a) route();
  else location.hash = a;
};
/* #verbindungen oder #beispiel, dahinter auf Wunsch ein Paket: So führt der Knopf auf der Paketseite direkt dorthin */
function route() {
  const [wo, paket] = location.hash.slice(1).split('/'),
    a = wo === 'beispiel' ? wo : 'verbindungen';
  if (MIT_TYPEN.includes(paket)) Object.assign(stand, { paket, typ: '', n: 0, reg: 0, liste: false });
  ende();
  if (a === 'beispiel') {
    stand.liste = false;
    if (!stand.paket) stand.paket = ANFANG;
  }
  ansicht = a;
  rahmen();
  if (!leiste) pakete();
  const mitte = wurzel.getElementById('mitte'),
    rechts = wurzel.getElementById('rechts');
  ende = (a === 'verbindungen' ? kugelZeigen : vorschauZeigen)(mitte, rechts, stand, { male, zeige });
  male();
  zaehlen();
}
/* Name in der Leiste: zurück zum Anfang, allen Paketen auf der Kugel */
app.addEventListener('click', e => {
  if (!e.target.closest('.ba-appbar__brand')) return;
  e.preventDefault();
  if (ansicht === 'verbindungen') return stand.geh({ paket: '', typ: '', liste: false });
  Object.assign(stand, { paket: '', typ: '', liste: false });
  zeige('verbindungen');
});
/* Erst mit dem Stil: Er gibt der Kugel ihre Größe und ihre Farben */
const los = () => {
  addEventListener('hashchange', route);
  addEventListener('resize', rahmen);
  route();
};
wurzel.querySelector('link').addEventListener('load', los);
wurzel.querySelector('link').addEventListener('error', los);
})();
