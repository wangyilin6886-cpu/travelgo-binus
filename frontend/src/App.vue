<!--
  App.vue —— 根组件，整个应用最外层的组件。
  它本身不显示任何内容，只放一个 <RouterView />：
  浏览器地址变化时，路由（src/router/index.js）找到对应的页面组件，显示在 RouterView 的位置。
  前台页面外面还套着 CustomerLayout（顶部导航），后台页面套着 AdminLayout（左侧菜单），
  这两层也是通过路由嵌套出来的，所以这里什么都不用写。
-->
<template>
  <RouterView />
</template>
