#include <stdio.h>

struct Drink {
    char name[21];
    int price;
    int count;
};

int main(void) {
    struct Drink d;
    scanf("%20s %d %d", d.name, &d.price, &d.count);
    printf("%s %d\n", d.name, d.price * d.count);
    return 0;
}
