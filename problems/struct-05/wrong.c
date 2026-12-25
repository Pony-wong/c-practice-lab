#include <stdio.h>

struct Item {
    char name[21];
    int stock;
};

int change(struct Item *q, int n) {
    struct Item copy = *q, *p = &copy;
    if (p->stock + n < 0) {
        return 0;
    }
    p->stock += n;
    return 1;
}

int main(void) {
    struct Item item;
    int q, n, fail = 0;
    scanf("%20s %d %d", item.name, &item.stock, &q);
    for (int i = 0; i < q; i++) {
        scanf("%d", &n);
        if (!change(&item, n)) {
            fail++;
        }
    }
    printf("%s %d %d\n", item.name, item.stock, fail);
    return 0;
}
