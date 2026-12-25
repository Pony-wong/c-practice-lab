#include <stdio.h>

struct Drink {
    char name[21];
    int price;
    int count;
};

int main(void) {
    int n, best = 0;
    struct Drink a[50];
    scanf("%d", &n);
    for (int i = 0; i < n; i++) {
        scanf("%20s %d %d", a[i].name, &a[i].price, &a[i].count);
    }
    for (int i = 1; i < n; i++) {
        if (a[i].price * a[i].count > a[best].price * a[best].count) {
            best = i;
        }
    }
    printf("%s %d\n", a[best].name, a[best].price * a[best].count);
    return 0;
}
