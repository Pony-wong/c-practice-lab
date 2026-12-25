// 和学生的代码编译在一起：记下每一块借来的内存，程序结束时看看有没有忘了还。
// 苹果自带的 clang 不支持这项检查，所以自己做。
#include <fcntl.h>
#include <mach-o/dyld.h>
#include <stdio.h>

// 系统原来的那几个函数。换个名字用，不然会和下面自己写的搅在一起
void *real_malloc(size_t size) __asm("_malloc");
void *real_calloc(size_t count, size_t size) __asm("_calloc");
void *real_realloc(void *old, size_t size) __asm("_realloc");
void real_free(void *address) __asm("_free");

struct Block {
    void *address;
    char *caller;  // 是代码里的哪个位置借的
    int number;    // 第几个借的
    struct Block *next;
};

// 按地址分成很多排，找的时候只看其中一排，不用从头找到尾
#define ROWS 4096
static struct Block *rows[ROWS];
static int borrowed = 0;

static struct Block **find(void *address) {
    struct Block **link = &rows[((size_t)address >> 4) % ROWS];
    while (*link != NULL && (*link)->address != address) {
        link = &(*link)->next;
    }
    return link;
}

static void *remember(void *address, void *caller) {
    struct Block *block = address == NULL ? NULL : real_malloc(sizeof(struct Block));
    if (block != NULL) {
        struct Block **link = find(address);
        block->address = address;
        block->caller = caller;
        block->number = borrowed++;
        block->next = *link;
        *link = block;
    }
    return address;
}

static void forget(void *address) {
    struct Block **link = find(address);
    struct Block *block = *link;
    if (block != NULL) {
        *link = block->next;
        real_free(block);
    }
}

void *lab_malloc(size_t size) {
    return remember(real_malloc(size), __builtin_return_address(0));
}

void *lab_calloc(size_t count, size_t size) {
    return remember(real_calloc(count, size), __builtin_return_address(0));
}

void *lab_realloc(void *old, size_t size) {
    void *address = real_realloc(old, size);
    if (address != NULL) {
        forget(old);
    }
    return remember(address, __builtin_return_address(0));
}

void lab_free(void *address) {
    forget(address);
    real_free(address);
}

// main 开始之前：让输出和在终端里一样，遇到换行就送出去。不然程序一崩溃，前面打印的就丢了。
__attribute__((constructor)) static void begin(void) {
    setvbuf(stdout, NULL, _IOLBF, BUFSIZ);
}

// main 结束之后：报告没还的内存和没关的文件，由 judge.py 来读
__attribute__((destructor)) static void finish(void) {
    struct Block *first = NULL;
    int left = 0, files = 0;
    for (int i = 0; i < ROWS; i++) {
        for (struct Block *block = rows[i]; block != NULL; block = block->next) {
            left++;
            if (first == NULL || block->number < first->number) {
                first = block;
            }
        }
    }
    for (int number = 3; number < 64; number++) {  // 0、1、2 是输入、输出和报错
        files += fcntl(number, F_GETFD) != -1;
    }
    // 程序每次运行都放在内存的不同位置，减掉这个偏移，才能查到是第几行；再减 1 才落在那次调用上
    char *place = first == NULL ? NULL : first->caller - _dyld_get_image_vmaddr_slide(0) - 1;
    fprintf(stderr, "\n[lab] blocks=%d files=%d place=0x%zx\n", left, files, (size_t)place);
}
