// 编译学生的代码时自动带上。让代码里的 malloc、free 改为调用 guard.c 里的版本，
// 这样才能知道哪些内存忘了还。这里不声明函数，所以忘写 #include <stdlib.h> 照样会报错。
#pragma redefine_extname malloc _lab_malloc
#pragma redefine_extname calloc _lab_calloc
#pragma redefine_extname realloc _lab_realloc
#pragma redefine_extname free _lab_free
